# T2/T3 decoder source diagnosis

```json
{
  "state": "source-review-pending",
  "purpose": "read-only parameter-unit diagnosis",
  "requests": [
    {
      "url": "https://raw.githubusercontent.com/indygreg/python-zstandard/7a77a7510b8ce068e4a103d29aea1b5ec829d8b6/c-ext/decompressor.c",
      "method": "GET",
      "state": "succeeded",
      "bytes": 56204,
      "sha256": "eafb771ea5f532eb2d23d3e4d97d242200b0ecc09b446274a3bd2468281977e7",
      "excerpts": [
        {
          "line": 19,
          "text": ""
        },
        {
          "line": 20,
          "text": "    ZSTD_DCtx_reset(decompressor->dctx, ZSTD_reset_session_only);"
        },
        {
          "line": 21,
          "text": ""
        },
        {
          "line": 22,
          "text": "    if (decompressor->maxWindowSize) {"
        },
        {
          "line": 23,
          "text": "        zresult = ZSTD_DCtx_setMaxWindowSize(decompressor->dctx,"
        },
        {
          "line": 24,
          "text": "                                             decompressor->maxWindowSize);"
        },
        {
          "line": 25,
          "text": "        if (ZSTD_isError(zresult)) {"
        },
        {
          "line": 26,
          "text": "            PyErr_Format(ZstdError, \"unable to set max window size: %s\","
        },
        {
          "line": 27,
          "text": "                         ZSTD_getErrorName(zresult));"
        },
        {
          "line": 28,
          "text": "            return 1;"
        },
        {
          "line": 57,
          "text": ""
        },
        {
          "line": 58,
          "text": "static int Decompressor_init(ZstdDecompressor *self, PyObject *args,"
        },
        {
          "line": 59,
          "text": "                             PyObject *kwargs) {"
        },
        {
          "line": 60,
          "text": "    static char *kwlist[] = {\"dict_data\", \"max_window_size\", \"format\", NULL};"
        },
        {
          "line": 61,
          "text": ""
        },
        {
          "line": 62,
          "text": "    PyObject *dict = NULL;"
        },
        {
          "line": 63,
          "text": "    Py_ssize_t maxWindowSize = 0;"
        },
        {
          "line": 64,
          "text": "    ZSTD_format_e format = ZSTD_f_zstd1;"
        },
        {
          "line": 65,
          "text": ""
        },
        {
          "line": 66,
          "text": "    self->dctx = NULL;"
        },
        {
          "line": 67,
          "text": "    self->dict = NULL;"
        },
        {
          "line": 68,
          "text": ""
        },
        {
          "line": 69,
          "text": "    if (!PyArg_ParseTupleAndKeywords(args, kwargs, \"|OnI:ZstdDecompressor\","
        },
        {
          "line": 70,
          "text": "                                     kwlist, &dict, &maxWindowSize, &format)) {"
        },
        {
          "line": 71,
          "text": "        return -1;"
        },
        {
          "line": 72,
          "text": "    }"
        },
        {
          "line": 73,
          "text": ""
        },
        {
          "line": 74,
          "text": "    if (dict) {"
        },
        {
          "line": 89,
          "text": "        goto except;"
        },
        {
          "line": 90,
          "text": "    }"
        },
        {
          "line": 91,
          "text": ""
        },
        {
          "line": 92,
          "text": "    self->maxWindowSize = maxWindowSize;"
        },
        {
          "line": 93,
          "text": "    self->format = format;"
        },
        {
          "line": 94,
          "text": ""
        },
        {
          "line": 95,
          "text": "    if (dict) {"
        },
        {
          "line": 96,
          "text": "        self->dict = (ZstdCompressionDict *)dict;"
        }
      ]
    },
    {
      "url": "https://raw.githubusercontent.com/indygreg/python-zstandard/7a77a7510b8ce068e4a103d29aea1b5ec829d8b6/docs/decompressor.rst",
      "method": "GET",
      "state": "succeeded",
      "bytes": 604,
      "sha256": "0fa3a3d04fcf9b38ec410f72de81a40b04b876e2a7369cee723f0dad5d951dff",
      "excerpts": []
    }
  ],
  "artifact_gets": 0,
  "imports": 0
}
```
