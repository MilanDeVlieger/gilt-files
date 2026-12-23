#!/usr/bin/env bash
# ffmpeg on a fresh runner; stops with an error when it is not there afterwards
command -v ffmpeg > /dev/null && command -v ffprobe > /dev/null && exit 0
for i in 1 2 3; do sudo apt-get update -qq > /dev/null 2>&1; sudo apt-get install -y -qq --no-install-recommends ffmpeg > /tmp/apt.log 2>&1 && break; sleep 8; done
ffmpeg -version | head -1 && ffprobe -version > /dev/null || { tail -20 /tmp/apt.log; exit 1; }
