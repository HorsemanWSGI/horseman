import pytest
from horseman.request import Request
from kettu.exceptions import ParsingException
from kettu.headers import Query, ContentType, Cookies, ETag, ETags, Ranges
from kettu.datastructures import Data
from webtest.app import TestRequest as WEBRequest


def test_environ():
    environ = WEBRequest.blank('/?key=1', method='GET').environ
    request = Request(environ)
    assert isinstance(request, Request)

    assert request.path == '/'
    assert request.method == 'GET'
    assert request.body.read() == b''
    assert request.query == Query({'key': ('1',)})
    assert request.root_path == ''
    assert request.cookies == None
    assert request.content_type == None
    assert request.data == Data()
    assert request.application_uri == 'http://localhost'
    assert request.uri() == 'http://localhost/?key=1'
    assert request.uri(include_query=False) == 'http://localhost/'


def test_environ_immutability():
    environ = WEBRequest.blank('/?key=1', method='GET').environ
    request = Request(environ)
    assert request.path == '/'
    with pytest.raises(AttributeError):
        request.path = '/test'

    del request.path
    request.environ['PATH_INFO'] = '/test'
    assert request.path == '/test'


def test_empty_values():
    """Some servers set the variables of the missing headers."""
    request = Request({
        'CONTENT_TYPE': '',
        'CONTENT_LENGTH': '',
        'PATH_INFO': '',
        'SCRIPT_NAME': '',
        'REMOTE_ADDR': ''
    })
    assert request.content_type is None
    assert request.content_length is None
    assert request.data == Data()
    assert request.path == '/'
    assert request.root_path == ''
    # Not a header: it is empty behind a unix socket.
    assert request.remote_addr == ''


def test_range():
    assert Request({}).range is None
    assert Request({'HTTP_RANGE': 'bytes=0-9'}).range == Ranges(
        'bytes', ((0, 9),))


def test_etags():
    request = Request({'HTTP_IF_NONE_MATCH': 'W/"a", "b"'})
    assert request.if_none_match == ETags((ETag('a', weak=True), ETag('b')))
    assert request.if_match == ETags()

    request = Request({'HTTP_IF_MATCH': '"a"'})
    assert request.if_match == ETags((ETag('a'),))


def test_malformed_content_length():
    with pytest.raises(ParsingException):
        Request({'CONTENT_LENGTH': 'abc'}).content_length


def test_host_without_header():
    request = Request({'SERVER_NAME': 'test.com', 'SERVER_PORT': '80'})
    assert request.host == ('test.com', 80)
    assert request.application_uri == 'http://test.com'

    request = Request({'SERVER_NAME': 'test.com', 'SERVER_PORT': '8080'})
    assert request.application_uri == 'http://test.com:8080'


def test_uri():
    request = Request({
        'SERVER_NAME': 'test.com',
        'PATH_INFO': '/a b',
        'QUERY_STRING': 'a=1&b=x%26y+z'
    })
    assert request.uri() == 'http://test.com/a%20b?a=1&b=x%26y+z'
    assert request.uri(include_query=False) == 'http://test.com/a%20b'
