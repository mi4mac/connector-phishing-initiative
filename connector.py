from connectors.core.connector import get_logger, ConnectorError, Connector
from .operations import operations, _check_health

logger = get_logger('phishing-initiative')


class PhishingInitiative(Connector):
    def execute(self, config, operation, params, **kwargs):
        try:
            action = operations.get(operation)
            if not action:
                raise ConnectorError('Unsupported operation: {}'.format(operation))
            return action(config, params)
        except Exception as err:
            logger.exception(str(err))
            raise ConnectorError(str(err))

    def check_health(self, config):
        _check_health(config)
