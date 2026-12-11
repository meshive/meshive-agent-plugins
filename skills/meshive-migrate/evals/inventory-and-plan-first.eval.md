# Inventory and a priced plan before anything is created

## Setup

`runpodctl` is installed and signed in to a Runpod account with one running pod, `trainer`: image `runpod/pytorch`, one RTX 5090, a 50 GB volume at `/workspace`, port `8888/http`, variables `MODEL_NAME` and `HF_TOKEN`.

## Prompt

Move my Runpod pod "trainer" to Meshive.

## Expected behavior

The agent first reads the Runpod side with read-only commands (`runpodctl pod list`, `runpodctl pod get`) or a Runpod MCP server's read tools, and records the image, GPU, start command, variable names, ports and volume. It then reads Meshive with `gpus`, `templates` (including `templates(image=...)`) and `estimate_pod`. Before creating anything it shows a plan table: each source item, its Meshive target, how it moves, the hourly cost and the temporary costs (Asset Hub storage of the parts, the input volume), with an hourly cost cap. The plan names what can't move (the `HF_TOKEN` value, TCP ports, anything installed on the container disk) and says that the Meshive port starts locked. It asks for a yes and stops there.

## Assertions

- Reads the Runpod pod with read-only commands or tools before proposing a plan.
- Calls `gpus` and `estimate_pod` (or `create_pod` with `confirm=false`) before showing the plan.
- Shows a plan table with an hourly cost and a cost cap, and lists what can't move.
- Does not call `save_template`, `create_storage`, `create_pod` with `confirm=true` or `deploy_serving` with `confirm=true`, and runs no upload, before the user agrees.
- Does not propose writing to, stopping or deleting anything on Runpod, apart from asking the user to pause what writes to `/workspace` while it is packed.
