"""
This script extracts the abstract of given paper, split its sentences and finally save the sentences in output file.
"""
from argparse import ArgumentParser

import nltk
from util import io_util
from util import xml_util

XML_TAG_PAPER_BODY = "paper_body"
XML_TAG_FIELD = "field"
XML_TAG_ANNOTATION = "annotation"
XML_TAG_CITATIONS = "citations"
XML_TAG_CITATION = "citation"
XML_TAG_DISCOURSE_SECTION = "discourse_section"
XML_TAG_LEXICON = "lexicon"
XML_TAG_TEXT = "text"

XML_ATTRIBUTE_DOCUMENT_ID = "document_id"
XML_ATTRIBUTE_SECTION_ID = "section_id"
XML_ATTRIBUTE_SECTION_NAME = "section_name"
XML_ATTRIBUTE_PARAGRAPH_ID = "paragraph_id"
XML_ATTRIBUTE_ENTITY = "entity"
XML_ATTRIBUTE_TARGET = "target"


def save_abstract(input_file, output_file):
    soup = xml_util.read_xml_file(input_file)
    for field in xml_util.get_all_tags(soup, XML_TAG_FIELD):
        # print(field.find(XML_TAG_ANNOTATION).find(XML_TAG_DISCOURSE_SECTION))
        if field.find(XML_TAG_ANNOTATION).find(XML_TAG_DISCOURSE_SECTION)[XML_ATTRIBUTE_SECTION_ID] == 'ABSTRACT':
            sentences = nltk.tokenize.sent_tokenize(xml_util.elem_to_text(field.find(XML_TAG_TEXT)))
            sentences = [sent[:-1].strip() if sent.endswith('.') else sent.strip() for sent in sentences]
            io_util.write_list_to_file(output_file, sentences)


if __name__ == "__main__":
    parser = ArgumentParser("Save the abstract sentences separated by lines in a text file.")
    parser.add_argument("input_discourse_path", help="The input path of the xml output file from discourse annotation.")
    parser.add_argument("output_path", help="The output path for the abstract sentences.")

    args = parser.parse_args()
    save_abstract(args.input_discourse_path, args.output_path)
