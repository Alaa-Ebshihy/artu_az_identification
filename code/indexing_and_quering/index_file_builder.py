"""
This scripts converts the semi annotated files to xml files suitable for solr indexing
"""
from argparse import ArgumentParser
from multiprocessing import Queue

from code.annotation import discourse_section_annotation
from code.util import io_util

XML_TAG_ADD = 'add'
XML_TAG_DOC = 'doc'
XML_TAG_FIELD = 'field'

XML_ATTRIBUTE_NAME = 'name'

XML_VALUE_ID = 'id'
XML_VALUE_DOCUMENT_ID = 'document_id'
XML_VALUE_PARAGRAPH_ID = 'paragraph_id'
XML_VALUE_CITATION = 'citation'
XML_VALUE_SECTION_ID = 'section_id'
XML_VALUE_SECTION_NAME = 'section_name'
XML_VALUE_LEXICON = 'lexicon'
XML_VALUE_TEXT = 'text'
XML_VALUE_TEXT_LMJM = 'text_lmjm'


def convert_to_solr_index(input_discourse_path, output_path):
    input_file_parsed = io_util.read_json(input_discourse_path)
    document_id = input_file_parsed[XML_VALUE_DOCUMENT_ID]

    docs = []
    for field in input_file_parsed['fields']:
        docs.append(construct_doc_tag(document_id, field))
    io_util.write_json(output_path, docs)


def construct_doc_tag(document_id, field):
    annotation = field[discourse_section_annotation.XML_TAG_ANNOTATION]
    doc = {}
    add_ids_to_doc(doc, document_id, field)
    add_annotation_to_doc(doc, annotation)
    add_text_to_doc(doc, field)
    return doc


def add_ids_to_doc(doc, document_id, field):
    paragraph_id = field[discourse_section_annotation.XML_ATTRIBUTE_PARAGRAPH_ID]
    doc[XML_VALUE_ID] = str(document_id) + "/" + str(paragraph_id)
    doc[XML_VALUE_DOCUMENT_ID] = document_id
    doc[XML_VALUE_PARAGRAPH_ID] = paragraph_id


def add_annotation_to_doc(doc, annotation):
    add_citation_to_doc(doc, annotation)
    add_discourse_section_to_doc(doc, annotation)
    add_lexicon_to_doc(doc, annotation)
    return doc


def add_citation_to_doc(doc, annotation):
    doc[XML_VALUE_CITATION] = annotation[discourse_section_annotation.XML_TAG_CITATIONS]


def add_discourse_section_to_doc(doc, annotation):
    discourse_section = annotation[discourse_section_annotation.XML_TAG_DISCOURSE_SECTION]
    doc[XML_VALUE_SECTION_ID] = discourse_section[discourse_section_annotation.XML_ATTRIBUTE_SECTION_ID]
    doc[XML_VALUE_SECTION_NAME] = discourse_section[discourse_section_annotation.XML_ATTRIBUTE_SECTION_NAME]


def add_lexicon_to_doc(doc, annotation):
    lexicon = annotation[discourse_section_annotation.XML_TAG_LEXICON]
    doc[XML_VALUE_LEXICON] = lexicon[discourse_section_annotation.XML_ATTRIBUTE_ENTITY]


def add_text_to_doc(doc, field):
    paragraph = ' '.join(field[discourse_section_annotation.XML_TAG_TEXT])
    doc[XML_VALUE_TEXT] = paragraph
    doc[XML_VALUE_TEXT_LMJM] = paragraph


def main(args):
    input_discourse_path = args.input_discourse_path
    output_path = args.output_path

    convert_to_solr_index(input_discourse_path, output_path)


def get_input_xml_papers_queue(input_dir):
    input_xml_papers = [file for file in io_util.list_files_in_dir(input_dir) if
                        io_util.is_file(io_util.join(input_dir, file))]
    input_xml_papers_queue = Queue()
    for input_file in input_xml_papers:
        if input_file.startswith('.'):
            continue
        input_xml_papers_queue.put(input_file)
    return input_xml_papers_queue


if __name__ == "__main__":
    parser = ArgumentParser("Building json input file for solr indexing.")
    parser.add_argument("input_discourse_path",
                        help="The input path of the json output file from discourse annotation.")
    parser.add_argument("output_path", help="The output json path for solr index.")

    args = parser.parse_args()
    main(args)
