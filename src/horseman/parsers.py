import orjson
import re
import typing as t
from http import HTTPStatus
from urllib.parse import parse_qsl
from kettu.constants import WEB_CHARSETS
from kettu.parsers.multipart import Multipart, charset_key
from kettu.exceptions import ContentTooLarge, HTTPError
from kettu.datastructures import Data
from kettu.headers import ContentType
from kettu.types import Boundary, Charset, MIMEType


MIME_TYPE_REGEX = re.compile(r"^multipart|[-\w.]+/[-\w.\+]+$")

# It is also given, by name, the parameters of the Content-Type.
Parser = t.Callable[..., Data]

# The client chooses the charset, and some codecs of python are slow enough to
# block the server.
CHARSETS = frozenset(map(charset_key, WEB_CHARSETS))


class BodyParser(dict[MIMEType, Parser]):

    def register(self, mimetype: str):
        if not MIME_TYPE_REGEX.fullmatch(mimetype):
            raise ValueError(f"{mimetype!r} is not a valid MIME Type.")

        def registration(parser: Parser) -> Parser:
            self[mimetype.lower()] = parser
            return parser

        return registration

    def parse(self, body: t.IO, header: str | ContentType) -> Data:
        if isinstance(header, str):
            header = ContentType.from_string(header)
        parser = self.get(header.mimetype)
        if parser is None:
            raise HTTPError(
                HTTPStatus.BAD_REQUEST,
                f"Unknown content type: {header.mimetype!r}.",
            )
        charset = header.options.get("charset")
        if charset is not None and charset_key(charset) not in CHARSETS:
            raise HTTPError(
                HTTPStatus.BAD_REQUEST, "Charset is not supported.")
        try:
            return parser(body, header.mimetype, **header.options)
        except ContentTooLarge as exc:
            raise HTTPError(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc)) from exc
        except ValueError as exc:
            raise HTTPError(HTTPStatus.BAD_REQUEST, str(exc))


# They ignore the parameters of the Content-Type they don't know.
parser = BodyParser()


@parser.register("application/json")
def json_parser(
        body: t.IO,
        mimetype: MIMEType,
        charset: Charset = "utf-8",
        **options: str
) -> Data:
    data = body.read()
    if not data:
        raise ValueError("The body of the request is empty.")
    try:
        jsondata = orjson.loads(data.decode(charset))
        return Data(json=jsondata)
    except orjson.JSONDecodeError:
        raise ValueError("Unparsable JSON body.")


@parser.register("multipart/form-data")
def multipart_parser(
    body: t.IO,
    mimetype: MIMEType,
    boundary: t.Optional[Boundary] = None,
    **options: str
) -> Data:
    if boundary is None:
        raise ValueError("Missing boundary in Content-Type.")
    # as_header quotes the boundary if needed, like '----=_Part_1'.
    content_type = ContentType(mimetype, {"boundary": boundary}).as_header()
    # Each part can declare its own charset.
    content_parser = Multipart(content_type, charsets=CHARSETS)
    try:
        while chunk := body.read(8192):
            content_parser.feed_data(chunk)
        # The only way to know that the body is not truncated.
        content_parser.close()
    except ContentTooLarge:
        raise
    except ValueError as exc:
        raise ValueError("Unparsable multipart body.") from exc
    return Data(form=content_parser.form)


@parser.register("application/x-www-form-urlencoded")
def urlencoded_parser(
    body: t.IO,
    mimetype: MIMEType,
    charset: Charset = "utf-8",
    **options: str
) -> Data:
    data = body.read()
    if not data:
        raise ValueError("The body of the request is empty.")
    try:
        form = parse_qsl(
            data.decode(charset), keep_blank_values=True, strict_parsing=True
        )
    except UnicodeDecodeError:
        raise ValueError(f"Failed to decode using charset {charset!r}.")
    return Data(form=form)
