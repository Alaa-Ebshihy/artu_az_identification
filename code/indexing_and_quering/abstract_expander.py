"""
Python script to query solr index to expand the sentences of abstract
"""
from argparse import ArgumentParser

from indexing_and_quering import index_file_builder
from util import io_util
from util import solr_util

SOLR_SCORE = 'score'

SECTION_ID_ABSTRACT = 'ABSTRACT'

DIRECTORY_NAME_BM25 = 'bm25'
DIRECTORY_NAME_LMJM = 'lmjm'

MAP_KEY_SENT = 'sent'
MAP_KEY_SIMILAR_PARAGRAPHS = 'similar_paragraphs'


def expand_abstract(document_id, solr_core, abstract_sent_in_file, output_path_prefix, solr_path):
    abstract_sentences = get_abstract_sentences(abstract_sent_in_file)
    similar_paragraphs_text = []
    similar_paragraphs_text_lmjm = []
    for sent in abstract_sentences:
        similar_paragraphs_text.append(get_similar_sent_paragraphs(document_id, solr_path, solr_core, 'text', sent))
        similar_paragraphs_text_lmjm.append(
            get_similar_sent_paragraphs(document_id, solr_path, solr_core, 'text_lmjm', sent))

    io_util.write_json(output_path_prefix + "_" + DIRECTORY_NAME_BM25 + ".json", similar_paragraphs_text)
    io_util.write_json(output_path_prefix + "_" + DIRECTORY_NAME_LMJM + ".json", similar_paragraphs_text_lmjm)


def get_abstract_sentences(abstract_sent_in_file):
    return io_util.read_file_into_list(abstract_sent_in_file)


def get_similar_sent_paragraphs(document_id, solr_host, collection, similarity_field, sent):
    start = 0
    rows = 10
    sent_to_similar_pargraphs_map = dict()
    sent_to_similar_pargraphs_map[MAP_KEY_SENT] = sent
    sent_to_similar_pargraphs_map[MAP_KEY_SIMILAR_PARAGRAPHS] = []

    while start < 100 and len(sent_to_similar_pargraphs_map[MAP_KEY_SIMILAR_PARAGRAPHS]) == 0:
        query_params = {'q': sent,
                        'fl': [SOLR_SCORE,
                               index_file_builder.XML_VALUE_ID,
                               index_file_builder.XML_VALUE_DOCUMENT_ID,
                               index_file_builder.XML_VALUE_PARAGRAPH_ID,
                               index_file_builder.XML_VALUE_SECTION_ID,
                               index_file_builder.XML_VALUE_SECTION_NAME,
                               index_file_builder.XML_VALUE_TEXT],
                        'fq': [index_file_builder.XML_VALUE_DOCUMENT_ID + ':' + str(document_id),
                               'NOT ' + index_file_builder.XML_VALUE_SECTION_ID + ':' + SECTION_ID_ABSTRACT],
                        'start': start,
                        'rows': rows,
                        'defType': 'edismax',
                        'qf': similarity_field}

        docs = solr_util.query_index(solr_host, collection, query_params)
        for doc in docs:
            similar_paragraph = dict()
            doc_id = doc[index_file_builder.XML_VALUE_DOCUMENT_ID][0]
            if doc_id != document_id: #TODO check how this happen to return different doc_ids
                continue
            similar_paragraph[index_file_builder.XML_VALUE_DOCUMENT_ID] = doc[index_file_builder.XML_VALUE_DOCUMENT_ID][0]
            similar_paragraph[index_file_builder.XML_VALUE_PARAGRAPH_ID] = doc[index_file_builder.XML_VALUE_PARAGRAPH_ID][0]
            similar_paragraph[index_file_builder.XML_VALUE_SECTION_ID] = doc[index_file_builder.XML_VALUE_SECTION_ID][0]
            similar_paragraph[
                index_file_builder.XML_VALUE_SECTION_NAME] = "" if index_file_builder.XML_VALUE_SECTION_NAME not in doc else \
            doc[index_file_builder.XML_VALUE_SECTION_NAME][0]
            similar_paragraph[index_file_builder.XML_VALUE_TEXT] = doc[index_file_builder.XML_VALUE_TEXT][0]
            similar_paragraph[SOLR_SCORE] = doc[SOLR_SCORE]
            sent_to_similar_pargraphs_map[MAP_KEY_SIMILAR_PARAGRAPHS].append(similar_paragraph)
        start = start + rows + 1
    return sent_to_similar_pargraphs_map


def main(args):
    document_id = args.document_id
    solr_core = args.solr_core
    abstract_sent_in_file = args.abstract_sent_in_file
    output_path_prefix = args.output_path_prefix
    solr_host = args.solr_host

    expand_abstract(document_id, solr_core, abstract_sent_in_file, output_path_prefix, solr_host)


if __name__ == "__main__":
    parser = ArgumentParser("Querying solr index to expand sentences of abstract.")
    parser.add_argument("document_id", help="The document id for to expand its abstract.")
    parser.add_argument("solr_core", help="The name of the core to index the docs to.")
    parser.add_argument("abstract_sent_in_file",
                        help="The directory that contains the abstract sentences of each paper.")
    parser.add_argument("output_path_prefix", help="The output prefix of the querying result for bm25 and lmjm.")
    parser.add_argument("--solr_host", default="http://localhost:8983", help="The host url of solr server.")

    args = parser.parse_args()
    main(args)
