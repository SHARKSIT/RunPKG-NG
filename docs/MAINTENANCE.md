# Maintenance

## A patch fails

The `kstuff` or `backpork` job stops with `... patch failed ... expected
exactly 1 occurrence`. This is intentional: upstream changed the code that a
patch script modifies, and no file is published until the patch is updated.

Relevant code:

* Kstuff-NG: `notify()` in `src/ldr/utils.c` (single place that sends console
  notifications) and `fpkg_notify_critical()` in `src/fpkg/a53_transport.c`
  (critical errors, kept on purpose). Patch: `tools/nonotify.py kstuff-ng`.
* BackPork: `notify()`, `mount_fakelibs()` and `patch_game()` in `main.c`.
  Patches: `tools/nonotify.py backpork` and `tools/backports.py`.

Update the patterns to match the new code, check them locally with

    python3 tests/test_backpork_patches.py <BackPork checkout>
    python3 tests/behavior_test.py <BackPork checkout>

and run the workflow again.

## The Kstuff-NG build fails

The `kstuff` job repeats the steps of kstuff-ng's own workflow
(`kstuff-ng/.github/workflows/build.yml`). When it changes upstream (new
dependency, new tool, new make target) the job shows a warning *Upstream
build recipe changed*. Compare the upstream workflow with the `kstuff` job in
`.github/workflows/build.yml`, copy the change, and update the hash in
`recipes.lock.json`:

    sha256sum <path-to-upstream-workflow>

BackPork has no workflow of its own: it is built as its README describes
(PS5 Payload SDK + `make`).

## Change the behaviour

* Backport folder: `BACKPORTS_DIR` in `tools/backports.py`.
* Pause between the payloads, port, retries: `PAUSE_MS`, `LOADER_PORT`,
  `CONNECT_TRIES` in `launcher/main.c`.
* Order of the payloads: `launcher/main.c` (`main`) and `launcher/payloads.S`.
  `tools/verify_bundle.py` checks the order of the embedded files.
