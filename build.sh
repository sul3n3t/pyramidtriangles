#!/bin/bash

if ! hash poetry
then
  echo "Installing poetry"
  curl -sSL https://install.python-poetry.org | python3 -
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "Installing python dependencies with poetry"
poetry install
