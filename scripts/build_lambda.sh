#!/bin/sh
# Build the folder that is uploaded to Lambda (Linux, arm64).
set -eu
cd "$(dirname "$0")/.."
rm -rf build/lambda build/lib
mkdir -p build/lambda
.venv/bin/python -c 'import tomllib; print("\n".join(tomllib.load(open("pyproject.toml","rb"))["project"]["dependencies"]))' > build/requirements.txt
.venv/bin/pip install -q -r build/requirements.txt --target build/lambda \
  --platform manylinux2014_aarch64 --platform manylinux_2_28_aarch64 \
  --python-version 3.13 --only-binary=:all:
cp -R core server build/lambda/
find build/lambda -name __pycache__ -prune -exec rm -rf {} +
cp infra/run.sh build/lambda/run.sh
chmod +x build/lambda/run.sh
