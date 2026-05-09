#!/usr/bin/env bash
set -euo pipefail

# Run this inside WSL Ubuntu.
# It builds AiSAQ native binaries and leaves artifacts under <AISAQ_ROOT>/build/apps.

: "${AISAQ_ROOT:=$HOME/aisaq-diskann}"
: "${AISAQ_BRANCH:=aisaq_release}"

if [ ! -d "$AISAQ_ROOT/.git" ]; then
  git clone --branch "$AISAQ_BRANCH" https://github.com/kioxia-jp/aisaq-diskann.git "$AISAQ_ROOT"
fi

sudo apt-get update
sudo apt-get install -y make cmake g++ libaio-dev libgoogle-perftools-dev clang-format libboost-all-dev liburing-dev libmkl-full-dev

cd "$AISAQ_ROOT"
git checkout "$AISAQ_BRANCH"
git pull --ff-only || true
git submodule update --init --recursive

mkdir -p build
cd build
cmake -DCMAKE_BUILD_TYPE=Release ..
make -j"$(nproc)"

echo "Build done."
echo "Expected binaries:"
echo "  $AISAQ_ROOT/build/apps/build_disk_index"
echo "  $AISAQ_ROOT/build/apps/search_disk_index"
