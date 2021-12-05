"""
An object that encapsulates the basic structure of tei.xml files for scientific papers parsing.
The implementation is taken from https://komax.github.io/blog/text/python/xml/parsing_tei_xml_python/
"""

from dataclasses import dataclass

from util import xml_util


class TEIFile(object):
    def __init__(self, filename):
        self.filename = filename
        self.soup = xml_util.read_xml_file(filename)
        self._body = None
        self._title = ''
        self._abstract = ''

    @property
    def doi(self):
        idno_elem = self.soup.find('idno', type='DOI')
        if not idno_elem:
            return ''
        else:
            return idno_elem.getText()

    @property
    def title(self):
        if not self._title:
            self._title = self.soup.title.getText()
        return self._title

    @property
    def abstract(self):
        if not self._abstract:
            paragraph_list = []
            for div in self.soup.abstract.find_all("div"):
                parent_section = 'abstract' if div.find("head") is None else xml_util.elem_to_text(div.find("head"))
                paragraph_list = paragraph_list + get_section_paragraphs(parent_section, div.find_all("p"))
            self._abstract = paragraph_list
        return self._abstract

    @property
    def authors(self):
        authors_in_header = self.soup.analytic.find_all('author')

        result = []
        for author in authors_in_header:
            pers_name = author.persname
            if not pers_name:
                continue
            first_name = xml_util.elem_to_text(pers_name.find("forename", type="first"))
            middle_name = xml_util.elem_to_text(pers_name.find("forename", type="middle"))
            sur_name = xml_util.elem_to_text(pers_name.surname)
            person = Person(first_name, middle_name, sur_name)
            result.append(person)
        return result

    @property
    def body(self):
        if not self._body:
            paragraph_list = []
            for div in self.soup.find("text").find("body").find_all("div"):
                if div.find("type") is None:
                    # print(div.find("head"))
                    paragraph_list = paragraph_list + get_section_paragraphs(xml_util.elem_to_text(div.find("head")),
                                                                             div.find_all("p"))
            self._body = paragraph_list
        return self._body


def get_section_paragraphs(section_head, paragraph_tag_list):
    section_paragraphs = []
    for paragraph_tag in paragraph_tag_list:
        sentences = get_paragraph_sentences(paragraph_tag)
        content = ' '.join(sentences)
        paragraph = Paragraph(content, section_head, get_paragraph_citation(paragraph_tag),
                              get_paragraph_lexicon(paragraph_tag), sentences)
        section_paragraphs.append(paragraph)
    return section_paragraphs


def get_paragraph_citation(paragraph_tag):
    ref_tags = paragraph_tag.find_all("ref", type='bibr')
    citation_list = []
    for ref_tag in ref_tags:
        if ref_tag.has_attr('target'):
            citation_list.append(ref_tag['target'])
    return citation_list


def get_paragraph_lexicon(paragraph_tag):
    ref_tags = paragraph_tag.find_all("ref", type='figure')
    lexicon = []
    for ref_tag in ref_tags:
        lexicon.append(xml_util.elem_to_text(ref_tag))
    return lexicon


def get_paragraph_sentences(paragraph_tag):
    sentence_tags = paragraph_tag.find_all("s")
    sentences = []
    for sent_tag in sentence_tags:
        sentences.append(xml_util.elem_to_text(sent_tag))
    return sentences


@dataclass
class Person:
    first_name: str
    middle_name: str
    sur_name: str


@dataclass
class Paragraph:
    content: str
    parent_section: str
    citations: list
    lexicon: list
    sentences: list
