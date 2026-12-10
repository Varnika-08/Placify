from flask.testing import FlaskClient
from werkzeug.datastructures import Headers


class CsrfTestClient(FlaskClient):
    def open(self, *args, **kwargs):
        method = kwargs.get('method', 'GET').upper()
        if method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            with self.session_transaction() as session:
                token = session.get('_csrf_token')
                if token is None:
                    token = 'unit-test-csrf-token'
                    session['_csrf_token'] = token
            headers = Headers(kwargs.get('headers'))
            headers.setdefault('X-CSRF-Token', token)
            kwargs['headers'] = headers
        return super().open(*args, **kwargs)
