# Test data policy

Victory Reels needs realistic test data: profile pictures, and videos of real
people doing pushups, squats, and planks to tune and validate rep counting.
None of that data is stored in this repository.

## Where it lives

All test data goes in `test-data/` at the repo root. That folder is gitignored and
is backed up privately, never pushed. Media uploaded while running the backend
locally goes to `backend/media/`, which is also gitignored.

```
test-data/
├── images/      # placeholder avatars / sample images (Creative Commons–labelled sources)
└── videos/      # exercise recordings from consenting volunteers
    └── CONSENT.md   # who agreed, when, and to what (kept with the data, not in git)
```

## Rules

1. **Volunteer videos need consent first.** Each person has agreed to their
   recordings being used as test/training data for this project. Record who
   agreed, when, and the scope in `test-data/videos/CONSENT.md`.
2. **People can withdraw.** If someone asks, delete their videos and any
   derived data (e.g. extracted rep timestamps).
3. **Never commit test data.** Not in this repo, not in issues, not in PR
   screenshots. The `.gitignore` blocks common media types as a backstop.
4. **Use it only for this project.** No sharing outside it, and no publishing
   without the person's separate permission.
5. **Images:** record where each one came from and its license. Anything without a
   clear license is for private testing only.
