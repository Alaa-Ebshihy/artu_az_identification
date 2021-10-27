"""
This script generates discourse section rule based annotation using meta data of scientific papers:
input: xml text of the papers in for of GROBID output.
output: xml for the semi annotation
"""

import json
from argparse import ArgumentParser

from bs4 import BeautifulSoup
from util import tei_file

ANNOTATION_CONFIG_FILE_PATH = "/work/code/configuration/annotation_config.json"  # TODO change as an argument
ANNOTATION_CONFIG_SECTIONS_STRUCTURE = "sections_structure"
ANNOTATION_CONFIG_HEADERS = "headers"
ANNOTATION_CONFIG_DEFAULT_HEADER = "default_header"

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

section_name_key_map = {}
default_section_name = ""


def annotate_with_discourse_section(input_xml_paper, semi_annotation_output_path, paper_id):
    input_file_parsed = tei_file.TEIFile(input_xml_paper)
    soup = BeautifulSoup(features='xml')
    paper_body = soup.new_tag(XML_TAG_PAPER_BODY)
    paper_body[XML_ATTRIBUTE_DOCUMENT_ID] = paper_id

    paragraph_id = 1
    for paragraph in input_file_parsed.abstract:
        paper_body.append(construct_field_xml_content(paragraph, paragraph_id))
        paragraph_id += 1

    for paragraph in input_file_parsed.body:
        paper_body.append(construct_field_xml_content(paragraph, paragraph_id))
        paragraph_id += 1

    with open(semi_annotation_output_path, "w", encoding='utf-8') as outfile:
        outfile.write(paper_body.prettify())

    outfile.close()
    return


def set_configuration():
    with open(ANNOTATION_CONFIG_FILE_PATH, 'r') as config_file:
        config = json.load(config_file)
    config_file.close()

    global default_section_name
    default_section_name = config[ANNOTATION_CONFIG_SECTIONS_STRUCTURE][ANNOTATION_CONFIG_DEFAULT_HEADER]

    sections_header_maps = config[ANNOTATION_CONFIG_SECTIONS_STRUCTURE][ANNOTATION_CONFIG_HEADERS]
    for header_map in sections_header_maps:
        for section_name in header_map['values']:
            section_name_key_map[section_name.lower()] = header_map['key']


def construct_field_xml_content(paragraph, paragraph_id):
    soup = BeautifulSoup(features='xml')
    field = soup.new_tag(XML_TAG_FIELD)
    field[XML_ATTRIBUTE_PARAGRAPH_ID] = paragraph_id

    annotation_tag = soup.new_tag(XML_TAG_ANNOTATION)
    # list citations
    annotation_tag.append(construct_citations_xml_tag(paragraph, soup))

    # add discourse section
    annotation_tag.append(construct_discourse_section_xml_tag(paragraph, soup))

    # add list of lexicon
    annotation_tag.append(construct_lexicon_xml_tag(paragraph, soup))

    field.append(annotation_tag)

    # add text tag
    field.append(construct_text_xml_tag(paragraph, soup))

    return field


def construct_citations_xml_tag(paragraph, soup):
    citations_tag = soup.new_tag(XML_TAG_CITATIONS)
    for citation in paragraph.citations:
        citation_tag = soup.new_tag(XML_TAG_CITATION)
        citation_tag[XML_ATTRIBUTE_TARGET] = citation
        citations_tag.append(citation_tag)
    return citations_tag


def construct_discourse_section_xml_tag(paragraph, soup):
    discourse_section_tag = soup.new_tag(XML_TAG_DISCOURSE_SECTION)
    discourse_section_tag[XML_ATTRIBUTE_SECTION_ID] = default_section_name
    for section_name in section_name_key_map:
        if section_name in paragraph.parent_section.lower():
            discourse_section_tag[XML_ATTRIBUTE_SECTION_ID] = section_name_key_map.get(section_name)
    discourse_section_tag[XML_ATTRIBUTE_SECTION_NAME] = paragraph.parent_section
    return discourse_section_tag


def construct_lexicon_xml_tag(paragraph, soup):
    lexicon_tag = soup.new_tag(XML_TAG_LEXICON)
    lexicon_tag[XML_ATTRIBUTE_ENTITY] = str(paragraph.lexicon)
    return lexicon_tag


def construct_text_xml_tag(paragraph, soup):
    text_tag = soup.new_tag(XML_TAG_TEXT)
    text_tag.string = paragraph.content
    return text_tag


def main(args):
    set_configuration()

    document_id = args.document_id
    input_xml_path = args.input_xml_path
    output_path = args.output_path

    annotate_with_discourse_section(input_xml_path, output_path, document_id)


if __name__ == "__main__":
    parser = ArgumentParser("Semi annotate paragraphs of scientific paper to categories according to the meta data.")
    parser.add_argument("document_id", help="A unique id to be assigned to the input paper.")
    parser.add_argument("input_xml_path", help="The input path of the xml paper from GROBID output.")
    parser.add_argument("output_path", help="The output path for the discourse annotation.")

    args = parser.parse_args()

    main(args)
