---
title: FreePBX Open Source - GIT Usage Notes
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10519232/FreePBX+Open+Source+-+GIT+Usage+Notes
system: freepbx
component: FreePBX Open Source - Using GIT
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

These are a list of some common GIT usage notes the developers of FreePBX have come across.

### Remove Merged Local Branches

wide1800

### Remove Merged Remote Branches

wide1800

### Submodule Updating Recursive:

wide1800

### Reverting Pushed Commits:

A single commit

wide1800doperf = true; }
# Make sure you want to revert the ENTIRE commit
git show 09098ae9
[..output of diff here..]
# If you're sure you want to revert the entire commit
git revert 09098ae9
# This will open up an editor, with the default saying you've reverted the commit. It would be nice if you could explain why. ]]>

Note that if you're reverting a commit that has since been changed by a DIFFERENT commit, you will get conflicts and you'll need to manually resolve them. This is one of the (many) reasons why it's good to do a few small, easily compartmented changes per commit.

The last couple of commits were written when I was well past the Ballmer Peak, and should be thrown away for the good of humanity. So I'm just going to revert everything I've done for the past few commits.

wide1800]]>
