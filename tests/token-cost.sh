#!/bin/sh
# Stage the relative imports so the original and the packed sources
# resolve exactly the same dependencies. The Enoch driver checks each image.
set -eu
root=$(mktemp -d build/token-tests/pair.XXXXXX)
cp examples/actors/routes.en "$root/"
cp -R examples/refined/shared "$root/"
exec build/token-tests/check "${3:-./bin/enochc}" ./bin/enoch-tokens "$root" "$1" "$2"
