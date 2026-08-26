# Quickstart

Install the SDK with `pip install acme-agents`. You need Python 3.11 or newer.

Create a client with your API key, then send a request:

```python
from acme import Client

client = Client(api_key="...")
reply = client.run("Summarize this document.")
print(reply.text)
```

The client retries failed requests twice by default. Set `retries=0` to disable it.

See the [API reference](https://example.com/docs) for the full list of options.
