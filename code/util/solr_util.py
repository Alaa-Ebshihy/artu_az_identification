"""
contains some helper functions to index and query from solr
"""

import json

import requests
from util import io_util

SOLR_SELECT_ENDPOINT = "select"
SOLR_UPDATE_ENDPOINT = "update"


def index_doc(solr_host, collection, doc):
    url = io_util.join(solr_host, "solr" + "/" + collection + "/" + SOLR_UPDATE_ENDPOINT + "?wt=json")
    headers = {"content-type": "application/json"}
    params = {"commit": "false"}
    data = {"add": {"doc": doc}}

    return requests.post(url, data=json.dumps(data), verify=False, params=params, headers=headers)


def commit(solr_host, collection):
    url = solr_host + "/solr" + "/" + collection + "/update?wt=json"
    headers = {"content-type": "application/json"}
    params = {"commit": "true"}

    return requests.post(url, verify=False, params=params, headers=headers)


def query_index(solr_host, collection, query_params):
    url = io_util.join(solr_host, "solr/" + collection + "/" + SOLR_SELECT_ENDPOINT)
    get_request = requests.get(url, verify=False, params=query_params)
    return get_request.json()['response']['docs']
