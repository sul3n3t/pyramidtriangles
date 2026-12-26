#!/bin/bash

# uv refuses to run here if it is older than required-version in pyproject.toml.
uv_is_current() {
  uv python dir >/dev/null 2>&1
}

# The uv installer puts it here, which may not be in PATH yet.
if ! uv_is_current
then
  export PATH="$HOME/.local/bin:$PATH"
  hash -r
fi

if ! uv_is_current
then
  echo "Installing uv"
  curl -LsSf https://github.com/astral-sh/uv/releases/latest/download/uv-installer.sh | sh
  hash -r
fi

if ! uv_is_current
then
  echo "uv is missing or too old, and could not be installed:" >&2
  uv python dir >&2
  exit 1
fi

echo "Installing Python and the dependencies with uv"
uv sync --locked
