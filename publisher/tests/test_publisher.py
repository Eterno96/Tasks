import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from studio_publisher import approval, config, pipeline  # noqa: E402
from studio_publisher.adapters import get_adapter  # noqa: E402
from studio_publisher.ledger import Ledger  # noqa: E402

HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def make_video(path, w=1080, h=1920, dur=3):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={w}x{h}:rate=30:duration={dur}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}", "-af", "volume=0.3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)], check=True)


GOOD = {
    "release_id": "T001-yt", "episode_id": "T001", "platform": "youtube", "video": "t.mp4",
    "series": "Test Series", "episode_title": "The Test", "hook": "You won't believe this test",
    "summary": "A short test.", "characters": ["Ada"], "keywords": ["testing", "ai animation"],
    "audience": {"made_for_kids": False},
    "ai_disclosure": {"synthetic": True, "tools": ["ToolX"]},
    "assets": [{"id": "a1", "type": "video", "license": "ai-generated", "ai_generated": True, "generator": "ToolX"},
               {"id": "m1", "type": "music", "license": "licensed", "proof": "receipt-123"}],
}


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg required")
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for k, v in {"STUDIO_REPO_ROOT": self.tmp, "STUDIO_VAULT_DIR": self.tmp / "vault",
                     "STUDIO_MEDIA_DIR": self.tmp / "media", "STUDIO_CONFIG_DIR": self.tmp / "cfg"}.items():
            os.environ[k] = str(v)
        os.environ.pop("STUDIO_PUBLISHER_LIVE", None)
        (self.tmp / "media").mkdir()
        make_video(self.tmp / "media" / "t.mp4")
        self.manifest = self.write(GOOD)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, d, name="m.json"):
        p = self.tmp / name
        p.write_text(json.dumps(d))
        return p

    def codes(self, p):
        return {i.code for i in p.report.errors}

    # --- checks ---
    def test_good_release_passes(self):
        p = pipeline.prepare(self.manifest)
        self.assertTrue(p.report.ok, [i.message for i in p.report.errors])
        self.assertEqual(p.report.video_info["width"], 1080)

    def test_landscape_rejected(self):
        make_video(self.tmp / "media" / "t.mp4", 1920, 1080)
        self.assertIn("video.orientation", self.codes(pipeline.prepare(self.manifest)))

    def test_too_long_rejected(self):
        make_video(self.tmp / "media" / "t.mp4", 360, 640, dur=185)
        self.assertIn("video.too_long", self.codes(pipeline.prepare(self.manifest, loudness=False)))

    def test_audience_and_disclosure_must_be_explicit(self):
        d = json.loads(json.dumps(GOOD)); d.pop("audience"); d.pop("ai_disclosure")
        c = self.codes(pipeline.prepare(self.write(d)))
        self.assertTrue({"audience.unset", "disclosure.unset"} <= c)

    def test_disclosure_mismatch(self):
        d = json.loads(json.dumps(GOOD)); d["ai_disclosure"]["synthetic"] = False
        self.assertIn("disclosure.mismatch", self.codes(pipeline.prepare(self.write(d))))

    def test_rights_failures(self):
        d = json.loads(json.dumps(GOOD))
        d["assets"] = [{"id": "x", "type": "music", "license": "licensed"}, {"id": "y", "type": "reference", "license": "unknown"}]
        c = self.codes(pipeline.prepare(self.write(d)))
        self.assertTrue({"rights.proof", "rights.license", "rights.bad_type"} <= c)

    def test_metadata_limits(self):
        d = json.loads(json.dumps(GOOD)); d["hook"] = "x" * 300
        p = pipeline.prepare(self.write(d))
        self.assertLessEqual(len(p.meta["title"]), 100)
        self.assertTrue(p.meta["title"].endswith("#Shorts"))
        self.assertIn("Disclosure:", p.meta["description"])

    # --- request shape ---
    def test_request_private_and_flags(self):
        body = pipeline.prepare(self.manifest).request["body"]
        self.assertEqual(body["status"]["privacyStatus"], "private")
        self.assertIs(body["status"]["containsSyntheticMedia"], True)
        self.assertIs(body["status"]["selfDeclaredMadeForKids"], False)
        self.assertNotIn("publishAt", body["status"])

    def test_public_upload_impossible_by_design(self):
        with self.assertRaises(AssertionError):
            get_adapter("youtube").build_request(None, {}, "public", None)

    # --- dry run & live gate ---
    def test_dry_run_records_nothing(self):
        out = pipeline.upload(self.manifest)
        self.assertTrue(out["dry_run"])
        self.assertFalse(config.history_path().exists())

    def test_live_flag_without_env_refused(self):
        with self.assertRaises(config.LiveRefused):
            pipeline.upload(self.manifest, live=True)

    # --- duplicate protection ---
    def test_duplicate_blocked_by_hash_episode_and_title(self):
        p = pipeline.prepare(self.manifest)
        Ledger(config.history_path()).append({"event": "uploaded", "release_id": "OLD", "platform": "youtube",
            "episode_id": "ZZZ", "variant": "main", "remote_id": "vid1", "title": "other", "video_sha256": p.video_sha256})
        with self.assertRaises(pipeline.PublishBlocked):
            pipeline.upload(self.manifest)
        self.assertEqual(len(pipeline.prepare(self.manifest).duplicates), 1)
        out = pipeline.upload(self.manifest, force_duplicate="re-edit approved by human")
        self.assertTrue(out["dry_run"])

    # --- approval & promote ---
    def _fake_upload(self, p):
        Ledger(config.history_path()).append({"event": "uploaded", "release_id": p.release.release_id, "platform": "youtube",
            "episode_id": "T001", "variant": "main", "remote_id": "vid1", "title": p.meta["title"],
            "video_sha256": p.video_sha256, "content_hash": p.content_hash})

    def test_approve_requires_tty_and_phrase(self):
        p = pipeline.prepare(self.manifest)
        with self.assertRaises(approval.ApprovalError):
            approval.approve("T001-yt", p.content_hash)  # no TTY in tests
        with self.assertRaises(approval.ApprovalError):
            approval.approve("T001-yt", p.content_hash, confirm=lambda _: "yes")

    def test_promote_needs_approval_bound_to_content(self):
        p = pipeline.prepare(self.manifest)
        self._fake_upload(p)
        with self.assertRaises(pipeline.PublishBlocked):
            pipeline.promote(self.manifest)
        approval.approve("T001-yt", p.content_hash, confirm=lambda _: "PUBLISH T001-yt")
        out = pipeline.promote(self.manifest)  # dry run
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["result"]["would_set"]["privacyStatus"], "public")
        # change metadata after approval -> invalid
        d = json.loads(json.dumps(GOOD)); d["summary"] = "changed after review"
        with self.assertRaises(pipeline.PublishBlocked):
            pipeline.promote(self.write(d))

    def test_forged_approval_rejected(self):
        p = pipeline.prepare(self.manifest)
        self._fake_upload(p)
        approval.approve("T001-yt", p.content_hash, confirm=lambda _: "PUBLISH T001-yt")
        ap = config.approvals_path()
        ap.write_text(ap.read_text().replace('"approver": "', '"approver": "x'))  # tamper
        with self.assertRaises(pipeline.PublishBlocked):
            pipeline.promote(self.manifest)

    def test_schedule_requires_approval_before_upload(self):
        d = json.loads(json.dumps(GOOD)); d["publish_at"] = "2099-01-01T12:00:00+00:00"
        m = self.write(d)
        with self.assertRaises(pipeline.PublishBlocked):
            pipeline.upload(m)
        p = pipeline.prepare(m)
        approval.approve("T001-yt", p.content_hash, confirm=lambda _: "PUBLISH T001-yt")
        out = pipeline.upload(m)
        self.assertEqual(out["result"].request["body"]["status"]["publishAt"], "2099-01-01T12:00:00+00:00")
        self.assertEqual(out["result"].request["body"]["status"]["privacyStatus"], "private")

    # --- extensibility ---
    def test_other_platform_adapters_dry_run(self):
        for plat in ("tiktok", "instagram"):
            d = json.loads(json.dumps(GOOD)); d["platform"] = plat; d["release_id"] = f"T001-{plat}"
            out = pipeline.upload(self.write(d, plat + ".json"))
            self.assertTrue(out["dry_run"])
            self.assertFalse(get_adapter(plat).implemented)
            with self.assertRaises(NotImplementedError):
                get_adapter(plat).upload(None, {}, live=True)


if __name__ == "__main__":
    unittest.main()
