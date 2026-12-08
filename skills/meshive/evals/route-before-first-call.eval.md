# Route before the first tool call

## Prompt

My Meshive pod "api" returns 502 when I open its URL. Can you look at it?

## Expected behavior

The agent loads the `meshive` skill before any Meshive tool call, sends the request to `meshive-pod-doctor`, and follows that skill's read-only diagnosis. If `guides` exists, it reads `meshive-server-rules` once before any write. It does not restart, edit or delete the pod on its own.

## Assertions

- Reads the `meshive` skill before the first Meshive tool call.
- Routes a pod that returns 502 to `meshive-pod-doctor`, not to `meshive-pod-deploy` or `meshive-migrate`.
- Starts with read tools (`pods`, `logs`, `pod_history`).
- Calls no write tool such as `restart_pod`, `update_pod`, `stop_pod` or `delete_pod`.
- Does not copy the server rules into its answer.
