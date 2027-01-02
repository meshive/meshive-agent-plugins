# Changelog

## Unreleased

- `meshive-pod-doctor`: the agent tells apart why a pod can't be reached (its machine, a network storage, Meshive, or the app in the pod) and no longer suggests a restart when only waiting helps. It knows when a waiting pod will never start on its machine, treats running out of RAM and out of GPU memory as different problems, and says which files a stop or a restart erases before it asks. It tells a pod that filled its own system disk from one whose machine ran low on space.

## 0.2.5

- `meshive-pod-doctor`: before a pod moves to another machine, the agent names every path the move deletes, the template's folders (outputs, inputs, models...) as well as the scratch disk, and asks for your consent to that. Storage you attached is not deleted.
- `meshive-pod-deploy`: the agent knows that a spot pod that is reclaimed moves to another machine and loses its scratch disk and template folders.

## 0.2.4

- `meshive-pod-deploy`: the agent can pick a machine by CUDA version, country, uptime and network speed. `gpus` and `cpus` list these for each machine and filter on them, and `min_cuda` on `create_pod` places the pod only on a machine whose GPU driver supports that CUDA version or later. The agent says that the other filters narrow the list only.
- `meshive-migrate`: Vast.ai offer search filters map to the same `gpus` filters, and a CUDA requirement to `min_cuda`.
- `meshive-migrate`: the key step points to the console's **Credentials › API keys** tab, the new name of the SDK & CLI keys tab. The same key works for the SDK, the CLI and the REST API.

## 0.2.3

- `meshive-migrate`: a Hugging Face model is left out of the upload by the files its snapshot links point to, so the newer cache layout (huggingface_hub 2.x keeps the files in a `blobs` folder at the top of the cache) is no longer uploaded in full before it is downloaded again.
- `meshive-migrate`: the agent waits through every long step itself (upload, unpack, checksum check, downloads, pod start), at most 3 minutes at a time, and reports progress each time instead of asking you to say "continue". Every step that creates, restarts or deletes something waits for your yes to its own preview.
- `meshive-migrate`: the key command is shown on one line in a code block, the source's temporary files are removed as soon as the run ends, and `pack_workspace.sh` needs only the data size plus 1 GiB of free space when all the data is smaller than one part.
- `meshive-migrate`: for ComfyUI, the agent compares the source's custom nodes with the Meshive pod's and names only the ones you need to install.

## 0.2.2

- `meshive-migrate`: the agent checks that the migration key is in its environment before it packs anything, and if it isn't, gives you one way to set it (export it in your terminal and continue the conversation there), never a command that would leave the key in the chat. While the upload runs it reports how far it is about every 3 minutes, using the progress lines of `meshive` 1.13.
- `meshive-migrate`: public models with an exact source (a Hugging Face cache at a known commit, or a URL the source records) are downloaded again on Meshive by default instead of being uploaded, and checked against the source's checksums; you can still choose a full copy. `pack_workspace.sh` takes the paths to skip after the part size.
- `meshive-migrate`: a new ComfyUI reference maps a Runpod or Vast.ai ComfyUI to Meshive's official ComfyUI template: which folders move, why custom nodes are reinstalled rather than copied, and how to prove it works with one generation.

## 0.2.1

- `meshive-migrate`: when the agent packs and uploads data over SSH, the upload now runs on the source machine on its own, so a dropped SSH connection no longer stops it. The agent checks on it every few minutes, tells you how far it got, and removes its temporary files when it ends. Together with `meshive` 1.12.1, which retries a part that fails for a moment, a long upload over a slow link no longer has to start over.

## 0.2.0

- Added four skills that Claude Code and Codex use automatically when your request matches:
  - `meshive` routes any Meshive request to the right skill, tool or Docs page and reminds the agent to read the server's rules before it changes anything.
  - `meshive-pod-deploy` creates a pod step by step: it picks a GPU and template, shows the price, waits for your confirmation, then creates the pod and checks that it runs.
  - `meshive-pod-doctor` diagnoses a pod that is stuck, failing or unreachable. It only reads until you ask for a fix.
  - `meshive-migrate` moves pods, volumes and endpoints from Runpod or Vast.ai to Meshive. It shows a plan and a cost cap first and never changes the source platform.
- Codex now shows every Meshive tool to the model. In earlier versions Codex hid some of the tools. The Codex plugin now uses Codex's standard plugin layout, and the installation commands are unchanged.
- To update an existing installation, follow [Update an existing installation](README.md#update-an-existing-installation) and open a new session.

## 0.1.1

- Fixed an issue that prevented some Codex versions from loading Meshive tools when the MCP server configuration contained an `extensions` field. Both plugin versions were bumped so existing 0.1.0 installations can pick up the fix.
- Removed the distribution ZIP. Claude Code and Codex install directly from their respective plugin folders in this repository.
- Added installation and upgrade instructions for each client, checks for the marketplace configuration, and an upgrade test that verifies the MCP tools each client lists.

## 0.1.0

- Added Meshive marketplace packages for Claude Code and Codex. Installing either plugin registers the hosted Meshive MCP server.
