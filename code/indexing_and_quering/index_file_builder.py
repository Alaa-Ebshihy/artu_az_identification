"""
This scripts converts the semi annotated files to xml files suitable for solr indexing
"""
import ast
from argparse import ArgumentParser
from multiprocessing import Queue

from annotation import discourse_section_annotation
from util import io_util
from util import xml_util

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
    input_file_parsed = xml_util.read_xml_file(input_discourse_path)
    document_id = xml_util.get_attr_value(
        xml_util.get_tag(input_file_parsed, discourse_section_annotation.XML_TAG_PAPER_BODY),
        discourse_section_annotation.XML_ATTRIBUTE_DOCUMENT_ID)
    fields = xml_util.get_all_tags(input_file_parsed, discourse_section_annotation.XML_TAG_FIELD)

    docs = []
    for field in fields:
        docs.append(construct_doc_tag(document_id, field))
    io_util.write_json(output_path, docs)


def construct_doc_tag(document_id, field):
    annotation = xml_util.get_tag(field, discourse_section_annotation.XML_TAG_ANNOTATION)
    doc = {}
    add_ids_to_doc(doc, document_id, field)
    add_annotation_to_doc(doc, annotation)
    add_text_to_doc(doc, field)
    return doc


def add_ids_to_doc(doc, document_id, field):
    paragraph_id = xml_util.get_attr_value(field, discourse_section_annotation.XML_ATTRIBUTE_PARAGRAPH_ID)
    doc[XML_VALUE_ID] = str(document_id) + "/" + str(paragraph_id)
    doc[XML_VALUE_DOCUMENT_ID] = document_id
    doc[XML_VALUE_PARAGRAPH_ID] = paragraph_id


def add_annotation_to_doc(doc, annotation):
    add_citation_to_doc(doc, annotation)
    add_discourse_section_to_doc(doc, annotation)
    add_lexicon_to_doc(doc, annotation)
    return doc


def add_citation_to_doc(doc, annotation):
    citations = xml_util.get_all_tags(xml_util.get_tag(annotation, discourse_section_annotation.XML_TAG_CITATIONS),
                                      discourse_section_annotation.XML_TAG_CITATION)
    doc[XML_VALUE_CITATION] = []
    for citation in citations:
        doc[XML_VALUE_CITATION].append(
            xml_util.get_attr_value(citation, discourse_section_annotation.XML_ATTRIBUTE_TARGET))


def add_discourse_section_to_doc(doc, annotation):
    discourse_section = xml_util.get_tag(annotation, discourse_section_annotation.XML_TAG_DISCOURSE_SECTION)
    doc[XML_VALUE_SECTION_ID] = xml_util.get_attr_value(discourse_section,
                                                        discourse_section_annotation.XML_ATTRIBUTE_SECTION_ID)

    doc[XML_VALUE_SECTION_NAME] = xml_util.get_attr_value(discourse_section,
                                                          discourse_section_annotation.XML_ATTRIBUTE_SECTION_NAME)


def add_lexicon_to_doc(doc, annotation):
    lexicon = xml_util.get_tag(annotation, discourse_section_annotation.XML_TAG_LEXICON)
    entities = ast.literal_eval(xml_util.get_attr_value(lexicon, discourse_section_annotation.XML_ATTRIBUTE_ENTITY))

    doc[XML_VALUE_LEXICON] = []
    for entity in entities:
        doc[XML_VALUE_LEXICON].append(entity)


def add_text_to_doc(doc, field):
    doc[XML_VALUE_TEXT] = xml_util.elem_to_text(xml_util.get_tag(field, discourse_section_annotation.XML_TAG_TEXT))
    doc[XML_VALUE_TEXT_LMJM] = xml_util.elem_to_text(xml_util.get_tag(field, discourse_section_annotation.XML_TAG_TEXT))


def construct_field_tag(attr_value, text):
    field = xml_util.create_tag(XML_TAG_FIELD)
    field = xml_util.set_elem_text(field, text)
    field = xml_util.add_attribute_to_elem(field, XML_ATTRIBUTE_NAME, attr_value)
    return field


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
    parser = ArgumentParser("Building xml input file for solr indexing.")
    parser.add_argument("input_discourse_path", help="The input path of the xml output file from discourse annotation.")
    parser.add_argument("output_path", help="The output xml path for solr index.")

    args = parser.parse_args()
    main(args)
