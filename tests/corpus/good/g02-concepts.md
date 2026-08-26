# How routing works

A request first hits the dispatcher. The dispatcher reads the `intent` field and
picks a handler from the registry.

If no handler matches, the request falls through to the default handler, which
returns a `404`. You can override the default in `config.yaml`.

Handlers run in a worker pool. Each worker processes one request at a time, so a
slow handler blocks only its own worker, not the whole pool.
