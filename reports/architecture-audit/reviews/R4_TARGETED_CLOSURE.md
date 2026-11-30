**Completed targeted EGM closure.** No direct blocker in the four documentation corrections.

- Restore detects stale journal prefixes against an independent synced checkpoint. Only a later receipt with the same correlation ID can close the intent.
- The provisional UUID is durable before POST, and the validated server UUID is durable before polling. A lost receipt requires exact reconciliation evidence or a hold.
- Shared cache reuse requires proof of the active worker’s model weights.
- ZIP packaging freezes the manifest and verifies the bytes streamed for every entry. A mismatch withholds the response and discards the temporary ZIP.

The test plan covers all four corrections. This review was limited to the documentation diff.
