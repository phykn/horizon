#!/usr/bin/env bash
set -e
git init -q && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm init && rm setup.sh
