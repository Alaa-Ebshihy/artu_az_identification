"""
Python script to index to solr
"""

from argparse import ArgumentParser

from util import io_util
from util import solr_util


def index_to_solr(solr_input_path, solr_core, solr_host):
    docs = io_util.read_json(solr_input_path)

    for doc in docs:
        solr_util.index_doc(solr_host, solr_core, doc)
    solr_util.commit(solr_host, solr_core)


def main(args):
    solr_input_path = args.solr_input_path
    solr_core = args.solr_core
    solr_host = args.solr_host

    index_to_solr(solr_input_path, solr_core, solr_host)


if __name__ == "__main__":
    parser = ArgumentParser("Building xml input file for solr indexing.")
    parser.add_argument("solr_input_path", help="The json file path of docs to index to solr.")
    parser.add_argument("solr_core", help="The name of the core to index the docs to.")
    parser.add_argument("--solr_host", default="http://localhost:8983", help="The host url of solr server.")

    args = parser.parse_args()
    main(args)
