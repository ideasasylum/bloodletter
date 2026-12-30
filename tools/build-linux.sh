#!/usr/bin/env bash
# Builds the four programs for Linux into a folder: tools/build-linux.sh DIR
# BLOOD_CC must be a clang wrapper with an Ubuntu 22.04 sysroot and ld.lld.
set -euo pipefail

out="$(cd "$1" && pwd)"
cd "$(dirname "$0")/.."
: "${BLOOD_CC:?set BLOOD_CC to a clang wrapper for Linux}"
export BLOOD_CPU=generic

blood build bloodletter.main --target linux-x64 -o "$out/bloodletter-linux"
blood build atproto.main --target linux-x64 -o "$out/bl-atproto-linux"
blood build contributions.main --target linux-x64 -o "$out/bl-contributions-linux"
blood build webmentions.main --target linux-x64 -o "$out/bl-webmentions-linux"
