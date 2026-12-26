# Changelog

## 1.0b2 (2026-12-26)

- Requires `kettu` >= 0.6. In a multipart form, the empty fields are kept,
  the `content_type` of a file is a string, and a file larger than 64 KiB is
  a temporary file instead of a `BytesIO`. The text is limited to 1 MiB and
  the form to 1000 parts: a 413 is answered beyond.

- A truncated multipart body is a 400, instead of an incomplete form.

- The charsets of the parts of a multipart form are restricted to those of
  the browsers.

- The malformed headers are a 400, instead of an unexpected error.
  `RangeNotSatisfiable` is a 416.

- The headers of a `HTTPError` are sent.

- An empty `CONTENT_TYPE` or `CONTENT_LENGTH` is the same as a missing one.

- An unknown charset or a malformed `Content-Length` is a 400, instead of an
  unexpected error. The charsets of a body are restricted to those of the
  browsers. The unknown parameters of a `Content-Type` are ignored.

- `Request.range` is `None` if the header is missing, instead of a 400.
  `if_match` and `if_none_match` are `ETags`, instead of a string.

- `Request.host` gives the port as an integer without a `Host` header.
  `application_uri` ended with `:80`.

- `Request.uri()` gives the query string as it was received. `a=1&b=2` became
  `a%3D1%26b%3D2`, a single parameter.

- `Mapping` accepts an environ without `SCRIPT_NAME`.

- `biscuits`, `frozendict`, `multidict` and `multifruits` are not dependencies
  anymore.

## 1.0a5 (2026-03-27)

- Fixed default value when calling `Query.get`.

## 1.0a4 (2026-03-24)

- Node `resolve` no longer takes a path_info. This is taken from the
  environ directly to avoid repetition.

## 1.0a3 (2026-03-24)

- Ensure headers cast key and value to str as requested.

## 1.0a2 (2026-03-24)

- Fixed Response Headers idempotency.

## 1.0a1 (2026-03-24)

- First alpha release with major cleanup and version pin.

## 0.6 (2022-08-25)

Major update.

- Simplified the parsing `Data` class by dropping the attempts at
  mimicking `MultiDict`. Parsing no longer separate files from form
  data and values are stored as a list of tuples containing (name, value).

- `FormData`, `TypeCastingDict` and `Query` classes were removed.

## 0.5 (2022-05-31)

- Multipart parser no longer adds empty values to the form multidict.

## 0.4 (2022-04-06)

- Fixed `FormData.to_dict` to handle empty or false values.

## 0.3 (2022-04-05)

- `PATH_INFO` is no longer expected to be there in the environ.
  Some WSGI Servers do NOT provide it if empty.
- Added path normalization in the Node `__call__` to avoid malformed
  path info.

## 0.2 (2021-10-08)

- First upload on pypi. Stable 0.2.

## 0.1 (2021-10-08)

- Initial release.
