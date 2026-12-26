import sys
import typing as t
from pathlib import PurePosixPath
from abc import ABC, abstractmethod
from collections import UserDict
from kettu.exceptions import (
    ContentTooLarge, HTTPError, ParsingException, RangeNotSatisfiable)
from horseman.abc.response import ResponseProtocol
from horseman.response import Response
from horseman.types import (
    WSGICallable, WSGIEnviron, StartResponse, ExceptionInfo)


class Node(ABC):

    @abstractmethod
    def resolve(self, environ: WSGIEnviron) -> WSGICallable:
        pass


class RootNode(Node):

    def handle_exception(self, exc_info: ExceptionInfo, environ: WSGIEnviron):
        """This method handles exceptions happening while the
        application is trying to render/process/interpret the request.
        """
        exctype, exc, traceback = exc_info
        if isinstance(exc, HTTPError):
            return Response(exc.status, body=exc.body, headers=exc.headers)

    def _resolve(self, environ: WSGIEnviron) -> WSGICallable:
        """Translate the errors of kettu, due to the request, into HTTPError.

        This is not done in `handle_exception`: the subclasses override it, and
        only have to know HTTPError.
        """
        try:
            return self.resolve(environ)
        except ContentTooLarge as exc:
            raise HTTPError(413, str(exc)) from exc
        except ParsingException as exc:
            raise HTTPError(400, str(exc)) from exc
        except RangeNotSatisfiable as exc:
            raise HTTPError(
                416, headers={"Content-Range": f"bytes */{exc.size}"}
            ) from exc

    def __call__(self, environ: WSGIEnviron, start_response: StartResponse):
        iterable = None
        try:
            iterable = self._resolve(environ)
            yield from iterable(environ, start_response)
        except Exception:
            iterable = self.handle_exception(sys.exc_info(), environ)
            if iterable is None:
                raise
            yield from iterable(environ, start_response)
        finally:
            if iterable is not None:
                closer: t.Optional[t.Callable[[], None]] = getattr(
                    iterable, 'close', None
                )
                if closer is not None:
                    try:
                        closer()
                    except Exception:
                        self.handle_exception(sys.exc_info(), environ)
                        raise


class Mapping(RootNode, UserDict, t.Mapping[str, WSGICallable]):

    def __setitem__(self, path: str, script: WSGICallable):
        super().__setitem__(str('/' / PurePosixPath(path)), script)

    def resolve(self, environ: WSGIEnviron) -> WSGICallable:
        uri = PurePosixPath(environ.get('PATH_INFO', '/'))
        for current in (uri, *uri.parents):
            if (script := self.get(str(current))) is not None:
                if current.parents:
                    # The server can omit it, if it is empty.
                    environ['SCRIPT_NAME'] = (
                        environ.get('SCRIPT_NAME', '') + str(current))
                if current != uri:
                    environ['PATH_INFO'] = f'/{uri.relative_to(current)}'
                else:
                    environ['PATH_INFO'] = '/'
                return script
        raise HTTPError(404)
