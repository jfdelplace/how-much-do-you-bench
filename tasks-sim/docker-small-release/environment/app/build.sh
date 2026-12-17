#!/bin/bash
# CI runs this script.
set -euo pipefail
image build /app -o /out/image
