# Draft community post (not posted)

Where: **not found.** The parent's README (read 2026-12-16) names no forum, chat or subreddit. Its links go to its GitHub pages and a viewer on ChatGPT Sites. Choose the place only if you know its users gather there. Replace LINK after the repository is public.

Post:

cpp3d is a Windows runner for petergpt/cpp-3d-styles: it extracts, builds and renders the studies from PowerShell, without Bash. On one Windows 11 PC, 646 of 646 studies built and drew their preview frame.

The documented render command needs Bash, and on my PC it failed. cpp3d does the same build and render steps natively and leaves the build scripts and study sources in your parent checkout unchanged. You still need Git, Python, clang++ with C++20 and FFmpeg with libx264.

This is an independent project, not affiliated with the parent. All the styles, studies and C++ code are by petergpt and contributors. I wrote the runner with an AI coding agent.

One limit: only a preview frame was drawn for all but two studies, and picture quality was checked by numbers only (SSIM against the parent's stills), not by a person looking. It was also tested on only one PC.

LINK
