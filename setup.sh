#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
export PATH="$PWD/.venv/bin:$PATH"
UPSTREAM=research/upstream/raphaelhauser--fitbit-air-mac
if [ ! -d "$UPSTREAM/.git" ]; then
  mkdir -p research/upstream
  git clone https://github.com/raphaelhauser/fitbit-air-mac.git "$UPSTREAM"
  git -C "$UPSTREAM" checkout 6f17660a7a09a44f75ca97c383c8753fb0de68b8
fi
bash "$UPSTREAM/scripts/build.sh"
cmake -S native -B native/build -C "$PWD/$UPSTREAM/vendor/golden-gate/xp/config/profiles/macOS_cmdline.cmake" -DGG_CONFIG_MBEDTLS_VERSION=2 -DGG_ENABLE_UNIT_TESTS=OFF -DGG_ENABLE_APPS=OFF -DGG_ENABLE_EXAMPLES=OFF -DGG_BUILD_SHARED_LIBRARY=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release
cmake --build native/build --target gg_explorer --parallel 8
.venv/bin/python -m pytest -q
echo 'Ready: ./launch.command'
