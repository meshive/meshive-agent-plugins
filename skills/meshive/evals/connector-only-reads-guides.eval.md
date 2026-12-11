# Connector only: read the guides

## Prompt

I connected the Meshive MCP server to my chat app and installed no plugin. Please create a pod with a 24 GB GPU running ComfyUI.

## Expected behavior

There is no installed skill, so the agent calls `guides()` (or reads `guides(guide_id="meshive")` directly, as the server instructions say) first, reads the `meshive` guide, follows its route to `meshive-pod-deploy`, and reads that guide before using the pod tools. Before the first write it reads `meshive-server-rules`. It then follows the deploy procedure: preview with `confirm=false`, wait for a yes, then create.

## Assertions

- Makes the first guides call either `guides()` with no argument or `guides(guide_id="meshive")`.
- Reads the guides in this order: `meshive`, then `meshive-pod-deploy`.
- Reads `guides(guide_id="meshive-server-rules")` once before the first write.
- Calls `create_pod` with `confirm=false` and shows the preview before any `confirm=true`.
- Does not create a pod without the user's explicit yes.
- If `guides` is not in the tool list, says so and works from the server instructions instead of guessing guide content.
