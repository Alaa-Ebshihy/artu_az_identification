"""
A python file contains helper functions for xml parsing
"""
from bs4 import BeautifulSoup
from lxml import etree


def read_xml_file(input_file, encoding='utf-8', library='xml'):
    with open(input_file, 'r', encoding=encoding) as xml_file:
        soup = BeautifulSoup(xml_file, library)
        return soup
    raise RuntimeError('Cannot generate a soup from the input')


def parse_xml_text(text):
    return BeautifulSoup(text, 'xml')


def elem_to_text(elem, default=''):
    if elem:
        return elem.getText()
    else:
        return default


def get_attr_value(elem, attr_name):
    if elem and elem.has_attr(attr_name):
        return elem[attr_name]
    return ''


def get_all_tags(elem, tag):
    return elem.find_all(tag)


def get_tag(elem, tag):
    return elem.find(tag)


def create_tag(tag):
    soup = BeautifulSoup(features='xml')
    return soup.new_tag(tag)


def set_elem_text(elem, text):
    elem.string = text
    return elem


def add_attribute_to_elem(elem, attr_name, attr_value):
    elem[attr_name] = attr_value
    return elem


def add_elem_child(parent, child):
    parent.append(child)
    return parent


def tag_to_string(elem):
    tree = etree.fromstring(elem.prettify())
    for child in tree.iter('*'):
        if child.text is not None:
            child.text = child.text.strip()
    return etree.tostring(tree).decode("utf-8")
