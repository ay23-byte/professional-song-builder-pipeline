# Singing runtime audit

Every successful **Song Builder CI** run now publishes a `singing-runtime-audit`
artifact. Open the run under **Actions → Song Builder CI → Artifacts** and download
that JSON report. You can also run **Actions → Audit Singing Runtime → Run workflow**
for an on-demand inventory.

The read-only audit reports CPU/RAM/disk, OS and Python version, NVIDIA visibility,
selected audio/runtime commands, optional Python modules, and whether known asset
configuration variables are present. It does not print secret values, execute the
configured renderer, download model weights, or change the runner.

This is deliberately **not** a singing qualification. A package being installed,
a GPU being visible, or a non-silent WAV existing does not prove that a model can
sing the requested language. Use **Qualify Singing Renderer** for a configured
backend, then listen to the resulting artifact before approving a language profile.

The workflow uses the standard GitHub-hosted Ubuntu runner and incurs no external
model/API dependency. It cannot see software installed on a personal Windows PC.
