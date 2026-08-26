# How the cache is working

The cache store the responses in memory. When a request come again, we return the
saved response instead to call the model again. This is make the system faster.

You can configure the size of cache in the settings. If the cache is full, the
oldest entry is removed for make room to the new one.

Please note the cache is not persist after restart. For keep the data, you must
enable the disk backend.
