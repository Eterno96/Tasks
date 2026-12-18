#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
printf '#!/usr/bin/env bash\nexec python3 scripts/hygiene_check.py --staged\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
echo "pre-commit hygiene hook installed"
