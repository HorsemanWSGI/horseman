import pytest
from io import BytesIO
from kettu.exceptions import HTTPError
from kettu.headers import ContentType
from kettu.datastructures import Data
from horseman.parsers import BodyParser, parser as default_parser


def test_parser_invalid_registration():
    parser = BodyParser()

    with pytest.raises(ValueError) as exc:

        @parser.register('foo')
        def test(body, mimetype, **options):
            pass

    assert str(exc.value) == "'foo' is not a valid MIME Type."


def test_parser_registration():
    parser = BodyParser()

    @parser.register('foo/bar')
    def test(body, mimetype, **options):
        pass

    assert parser.get('foo/bar') == test


def test_parser_registration_override():
    parser = BodyParser()

    @parser.register('foo/bar')
    def test(body, mimetype, **options):
        pass

    assert parser.get('foo/bar') == test

    @parser.register('foo/bar')
    def test2(body, mimetype, **options):
        pass

    assert parser.get('foo/bar') == test2


def test_unknown_parser():
    parser = BodyParser()

    with pytest.raises(HTTPError) as exc:
        parser.parse(BytesIO(b'body'), 'foo/bar')

    assert exc.value.status == 400
    assert exc.value.body == b"Unknown content type: 'foo/bar'."

    @parser.register('foo/bar')
    def test(body, mimetype, **options):
        return Data()

    data = parser.parse(BytesIO(b'body'), 'foo/bar')
    assert isinstance(data, Data)

    data = parser.parse(BytesIO(b'body'), 'foo/bar; charset=UTF-8')
    assert isinstance(data, Data)


def test_parser_with_mimetype():
    parser = BodyParser()
    contenttype = ContentType('foo/bar', options={})

    @parser.register('foo/bar')
    def test(body, mimetype, **options):
        return Data()

    data = parser.parse(BytesIO(b'body'), contenttype)
    assert isinstance(data, Data)


@pytest.mark.parametrize('mimetype, body, expected', [
    ('application/json', b'{"a": 1}', Data(json={'a': 1})),
    ('application/x-www-form-urlencoded', b'a=1', Data(form=[('a', '1')])),
    ('multipart/form-data; boundary=foo', b'--foo--', Data(form=[])),
])
def test_content_type_parameters(mimetype, body, expected):
    header = mimetype + '; version=1; charset=UTF8'
    assert default_parser.parse(BytesIO(body), header) == expected


@pytest.mark.parametrize('charset', ['unknown', 'punycode'])
def test_unsupported_charset(charset):
    with pytest.raises(HTTPError) as exc:
        default_parser.parse(
            BytesIO(b'{}'), f'application/json; charset={charset}')
    assert exc.value.status == 400
    assert exc.value.body == b'Charset is not supported.'
