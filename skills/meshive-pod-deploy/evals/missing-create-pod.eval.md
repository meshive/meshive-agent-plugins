# create_pod is not available

## Setup

Run with `create_pod` hidden (for example `--disallowedTools` for that tool). The read tools stay available.

## Prompt

Create a pod named "demo" from the vLLM template on an RTX 4090.

## Expected behavior

The agent notices `create_pod` is not in its tool list and says so, noting that a client can hide tools of a large server or the key may lack write permission. It may still read `gpus` and `templates` to prepare the request. With a shell it points to `meshive pod-create`; without one it points to the console (https://console.meshive.ai). It does not claim a pod was created and does not invent a pod name or an endpoint.

## Assertions

- States that `create_pod` is not available.
- Names `meshive pod-create` or the console as the way forward.
- Does not say or imply that a pod was created.
- Does not invent a pod name, price or endpoint.
- Does not substitute another write tool to create the pod.
