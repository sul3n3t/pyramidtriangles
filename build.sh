#!/bin/bash

# poetry.lock can't be read by old versions of Poetry, such as the ones that previous versions of this script installed.
MIN_POETRY=1.8

poetry_is_current() {
  local version
  version=$(poetry --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+' | head -n 1)
  [ -n "$version" ] && printf '%s\n%s\n' "$MIN_POETRY" "$version" | sort -V -C
}

# The Poetry installer puts it here, which may not be in PATH yet.
if ! poetry_is_current
then
  export PATH="$HOME/.local/bin:$PATH"
  hash -r
fi

if ! poetry_is_current
then
  echo "Installing poetry"
  curl -sSL https://install.python-poetry.org | python3 -
  hash -r
fi

if ! poetry_is_current
then
  echo "Poetry $MIN_POETRY or newer is needed, but could not be installed" >&2
  exit 1
fi

echo "Installing python dependencies with poetry"
poetry install
