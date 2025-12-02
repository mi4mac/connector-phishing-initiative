import json
import requests
from connectors.core.connector import get_logger, ConnectorError

logger = get_logger('phishing-initiative')


class phishingInitiative(object):

    def __init__(self, config, *args, **kwargs):
        self.hostname = config.get('host')
        # Ensure hostname always has a URL scheme to avoid "Invalid URL '...': No scheme supplied" errors
        if self.hostname and not self.hostname.startswith(('http://', 'https://')):
            self.hostname = 'https://{}'.format(self.hostname)
        self.api_key = config.get('api_key')
        self.url = '{}/api/v1/'.format(self.hostname)
        self.sslVerify = config.get('verify')

    def make_rest_call(self, url, method, params=None, data=None):
        try:
            url = self.url + url
            # Match the Phishing Initiative API usage: for simple GET lookups, only send the
            # Authorization header (no Content-Type) and construct the full URL including query.
            headers = {"Authorization": "Token {}".format(self.api_key)}
            if data is not None:
                headers['Content-Type'] = 'application/json'

            response = requests.request(method, url, headers=headers,
                                        verify=self.sslVerify, params=params, data=data)
            if response.ok:
                logger.info('Successfully got response for url {}'.format(url))
                if 'json' in str(response.headers):
                    return response.json()
                else:
                    return response.content
            else:
                logger.error(response.content)
                raise ConnectorError(
                    {'status_code': response.status_code, 'message': response.content})
        except requests.exceptions.SSLError:
            raise ConnectorError('SSL certificate validation failed')
        except requests.exceptions.ConnectTimeout:
            raise ConnectorError('The request timed out while trying to connect to the server')
        except requests.exceptions.ReadTimeout:
            raise ConnectorError(
                'The server did not send any data in the allotted amount of time')
        except requests.exceptions.ConnectionError:
            raise ConnectorError('Invalid endpoint or credentials')
        except Exception as err:
            raise ConnectorError(str(err))


def url_reputation(config, params):
    try:
        obj = phishingInitiative(config)
        # Build the endpoint exactly as in the working curl example:
        # /api/v1/urls/lookup/?url=https://test.com
        endpoint = "urls/lookup/?url={}".format(params.get('url'))
        return obj.make_rest_call(endpoint, 'GET')
    except Exception as err:
        logger.exception(str(err))
        raise ConnectorError(str(err))


def _check_health(config):
    try:
        obj = phishingInitiative(config)
        # Use the same pattern as the curl test that returned 200 OK
        endpoint = "urls/lookup/?url=https://test.com"
        obj.make_rest_call(endpoint, 'GET')
        return True
    except Exception as err:
        logger.exception(str(err))
        raise ConnectorError(str(err))


operations = {
    'url_reputation': url_reputation
}

