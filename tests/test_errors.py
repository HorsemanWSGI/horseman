import pytest
import webtest
from kettu.exceptions import ContentTooLarge, HTTPError, RangeNotSatisfiable
from horseman.mapping import RootNode
from horseman.request import Request
from horseman.response import Response


class Node(RootNode):

    def __init__(self, view):
        self.view = view

    def resolve(self, environ):
        self.view(Request(environ))
        return Response(200)


class CustomNode(Node):
    """It only knows HTTPError."""

    def handle_exception(self, exc_info, environ):
        if isinstance(exc_info[1], HTTPError):
            return Response(exc_info[1].status, body=b'custom')


def fail(error):
    def view(request):
        raise error
    return view


def test_malformed_header():
    def view(request):
        request.accept

    headers = {'Accept': 'html'}
    response = webtest.TestApp(Node(view)).get(
        '/', headers=headers, status=400)
    assert response.body == b'Media type is malformed.'

    response = webtest.TestApp(CustomNode(view)).get(
        '/', headers=headers, status=400)
    assert response.body == b'custom'


def test_content_too_large():
    app = webtest.TestApp(Node(fail(ContentTooLarge('Too large.'))))
    assert app.get('/', status=413).body == b'Too large.'


def test_range_not_satisfiable():
    app = webtest.TestApp(Node(fail(RangeNotSatisfiable(10))))
    response = app.get('/', status=416)
    assert response.headers['Content-Range'] == 'bytes */10'


def test_error_headers():
    app = webtest.TestApp(Node(fail(HTTPError(405, headers={'Allow': 'GET'}))))
    assert app.get('/', status=405).headers['Allow'] == 'GET'


def test_error_of_the_application():
    """A ValueError is not the fault of the client."""
    app = webtest.TestApp(Node(fail(ValueError('oops'))))
    with pytest.raises(ValueError):
        app.get('/')
