import logging
import json
import requests
import warnings

from typing import Optional, Union
from urllib.parse import quote_plus

from pyscicat.client import ScicatClient, ScicatLoginError
from pyscicat.model import Dataset, DerivedDataset, RawDataset

logger = logging.getLogger(__name__)


def _safe_headers(headers):
    '''Return headers with credentials redacted for logging.'''
    return {
        key: '<redacted>' if key.casefold() == 'authorization' else value
        for key, value in headers.items()
    }


def _normalize_token(token):
    '''Strip whitespace and an optional "Bearer " prefix from a token.'''
    if not isinstance(token, str):
        return token
    token = token.strip()
    if token.casefold().startswith('bearer '):
        token = token[len('bearer '):].strip()
    return token


# ========================================================================
# Client
# ========================================================================
# I'm not sure if the "client" should be a subclass of ScicatClient or just a fxn.
class CAMMClient(ScicatClient):
    '''
    Difference from ScicatClient:

        __init__
            -> add "auth method"
        login
            -> calls self.get_token (instead of pyscicat.client.get_token)
        get_token
            -> moved pyscicat.client.get_token to self.get_token
            -> call self._log_in_via_users_login instead of pyscicat.client.*
        _log_in_via_users_login
            -> enable ldap login
    '''

    def __init__(
            self,
            base_url: str,
            token: Optional[str] = None,
            username: Optional[str] = None,
            password: Optional[str] = None,
            timeout_seconds: Optional[int] = None,
            auto_login=True,
            auth_method="ldap",
            verify=True
        ):
        """Initialize a new instance. This method attempts to create a token
        from the provided username and password

        Parameters
        ----------
        base_url : str
            Base url. e.g. `http://localhost:3000/api/v3`
        username : str
            username to login with
        password : str
            password to login with
        timeout_seconds : [int], optional
            timeout in seconds to wait for http connections to return, by default None
        """
        if not base_url:
            warnings.warn(f'base_url not specified or empty: base_url={base_url}')
            self._base_url = base_url
        else:
            self._base_url = base_url.strip('/')
        self._timeout_seconds = (
            timeout_seconds  # we are hitting a transmission timeout...
        )
        self._username = username  # default username
        self._password = password  # default password
        self._token = _normalize_token(token)  # store token here
        self._headers = {}  # store headers
        self._auth_method = auth_method
        self._verify = verify

        if not self._token:
            if not self._username or not self._password:
                raise ValueError("SciCat login credentials (username, password) must be provided if token is not provided")
            if auto_login:
                self.login()
        else:
            self._headers["Authorization"] = f"Bearer {self._token}"

    def _make_limits(
            self,
            skip: Optional[int] = None,
            limit: Optional[int] = None,
            order_by: Optional[str] = None,
        ) -> str:
        """
        Given the optional components, return a dict representation of the
        standard limit filter for a query.
        """
        limits = {}
        if skip is not None:
            limits["skip"] = skip
        if limit is not None:
            limits["limit"] = limit
            limits["order"] = "createdAt:desc"
        if order_by is not None:
            limits["order"] = order_by
        return limits

    def datasets_create(
        self, dataset: Union[Dataset, RawDataset, DerivedDataset]
    ) -> str:
        """
        Upload a new dataset. Uses the generic dataset endpoint.
        Relies on the endpoint to sense the dataset type.
        This function was renamed.
        It is still accessible with the original names for backward compatibility.
        The original names were create_dataset and upload_new_dataset.

        Parameters
        ----------
        dataset : Dataset
            Dataset to create

        Returns
        -------
        str
            pid of the dataset

        Raises
        ------
        ScicatCommError
            Raises if a non-20x message is returned
        """
        url = f'{self._base_url}/datasets'

        READONLY = {"createdBy", "updatedBy", "createdAt", "updatedAt", "history"}
        payload = dataset.model_dump(
            mode="json",
            exclude=READONLY,
            exclude_none=True,
        )

        res = requests.post(
            url=url,
            json=payload,
            headers=self._headers,
            timeout=self._timeout_seconds,
            stream=False,
            verify=self._verify,
        )
        if not res.ok:
            logger.debug(f'url => {res.url}')
            logger.debug('headers => %s', _safe_headers(self._headers))
            content = json.loads(res.content.decode())
            logger.debug(f'content.message => {content["message"]}')
            logger.debug(f'payload => {payload}')
            res.raise_for_status()
        return res.json()

    # Alias for backwards compatibility.
    upload_new_dataset = datasets_create
    create_dataset = datasets_create

    def datasets_get_one(self, pid: str) -> Optional[dict]:
        """
        Gets dataset with the pid provided.
        This function has been renamed. The previous name has been maintained
        for backward compatibility.
        The previous name was get_dataset_by_pid.

        Parameters
        ----------
        pid : string
            pid of the dataset requested.
        """
        logger.debug(f'pid => {pid}')
        logger.debug(f'quote_plus(pid) => {quote_plus(pid)}')
        url = f'{self._base_url}/datasets/{quote_plus(pid)}'
        res = requests.request(
            method='GET',
            url=url,
            headers=self._headers,
            timeout=self._timeout_seconds,
            stream=False,
            verify=self._verify,
        )
        res.raise_for_status()
        return res.json()

    # Alias for backwards compatibility.
    get_dataset_by_pid = datasets_get_one

    def datasets_get_many(
            self,
            filter_fields: Optional[dict] = None,
            include_fields: Optional[list] = None,
            skip: Optional[int] = None,
            limit: Optional[int] = None,
            order_by: Optional[str] = None,
        ) -> Optional[list[dict]]:
        """
        Gets datasets using the simple filter mechanism.
        You should favor this call when your search is not complex.
        (For resource-intensive queries use datasets_find instead.)
        This function has been renamed and the old names have been maintained
        for backward compatibility.
        The previous names are find_datasets and get_datasets.

        For example, a search for Datasets of a given proposalId would have
        ```python
        filter_fields = {"proposalId": "1234"}
        ```
        A search for Datasets with no proposalId would be:
        ```python
        filter_fields = {"proposalId": ""}
        ```
        If you want to search on partial strings, you can use "like":
        ```python
        filter_fields = {"proposalId": {"like":"123"}}
        ```

        Parameters
        ----------
        filter_fields : dict
            Dictionary of filtering fields. Must be json serializable.

        skip : int
            number of items to skip

        limit : int
            number of items to return
            if this is set, and "order_by" is not, "order_by" gets the default "createdAt:desc"

        order_by : str
            The field to use when sorting results, and the sort direction.
            Composed of a string "field:direction" , where "direction" is "asc" or "desc".
        """
        filter = {}

        filter["limits"] = self._make_limits(skip, limit, order_by)

        if filter_fields is not None:
            filter["where"] = filter_fields
        if include_fields is not None:
            # When we switch to the v4 API, there will be no need to wrap these
            # in "relation" objects like this.
            filter["include"] = [{"relation": r} for r in include_fields]

        url = f'{self._base_url}/datasets'
        res = requests.request(
            method='GET',
            url=url,
            params=filter,
            headers=self._headers,
            timeout=self._timeout_seconds,
            stream=False,
            verify=self._verify,
        )
        res.raise_for_status()
        return res.json()

    # Alias for backwards compatibility.
    get_datasets = datasets_get_many

    def login(self):
        """
        Attempts to authenticate.

        If a token was provided, use it directly and verify it with a
        lightweight API request. Otherwise, exchange the stored username and
        password for a token.
        Does not check if authentication has already occurred.
        """
        if self._token:
            self._headers["Authorization"] = f"Bearer {self._token}"
            logger.info("Verifying provided token")
            self.datasets_get_many(limit=1)
            logger.debug('headers => %s', _safe_headers(self._headers))
            return

        if not self._username or not self._password:
            raise ValueError(
                "SciCat login credentials (username, password) must be "
                "provided if token is not provided"
            )

        self._token = self.get_token(
            self._base_url,
            self._username,
            self._password,
            headers=self._headers
        )
        self._headers["Authorization"] = f"Bearer {self._token}"
        logger.debug('headers => %s', _safe_headers(self._headers))

    def get_token(self, base_url, username, password, headers={}):
        """
        logs in using the provided username / password combination
        and receives token for further communication use
        """
        logger.info("Getting new token")

        response = self._log_in_via_users_login(base_url, username, password, headers)
        logger.debug(f'response => {response}')
        if response.ok:
            return response.json()["id"]  # not sure if semantically correct

        try:
            response_text = response.json()
        except json.decoder.JSONDecodeError:
            response_text = response.text
        logger.error(f"Failed log in:  {response_text}")
        raise ScicatLoginError(response.content)

    def _log_in_via_users_login(self, base_url, username, password, headers={}):
        # EG: 'https://scicat-ciren.cn.isaac.utk.edu/api/v3/auth/ldap'
        if self._auth_method.casefold() == "ldap":
            login_url = f'{base_url}/auth/ldap'
        else:
            login_url = f'{base_url}/auth/login'

        logger.debug(f'login_url="{login_url}"')
        response = requests.post(
            login_url,
            json={"username": username, "password": password},
            headers=headers,
            stream=False,
            verify=self._verify,
        )
        if not response.ok:
            try:
                response_text = response.json()
            except json.decoder.JSONDecodeError:
                response_text = response.text
            logger.info(f" Failed to log in via endpoint Users/login: {response_text}")
        response.raise_for_status()
        return response


def get_client(token=None, username=None, password=None, base_url=''):
    return CAMMClient(base_url=base_url, token=token, username=username, password=password)
