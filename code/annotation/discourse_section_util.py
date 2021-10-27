"""
Python script contains utils functions for discourse section annotation
"""
from util import io_util

ANNOTATION_CONFIG_FILE_PATH = "/work/code/configuration/annotation_config.json"
ANNOTATION_CONFIG_SECTIONS_STRUCTURE = "sections_structure"
ANNOTATION_CONFIG_HEADERS = "headers"
ANNOTATION_CONFIG_DEFAULT_HEADER = "default_header"

section_name_key_map = {}
default_section_name = ""


def find_discourse_section(section_name):
    for discourse_section in section_name_key_map:
        if discourse_section in section_name.lower() and section_name_key_map[discourse_section] != 'ABSTRACT':
            return section_name_key_map[discourse_section]
    return default_section_name


def set_configuration():
    config = io_util.read_json(ANNOTATION_CONFIG_FILE_PATH)

    global default_section_name
    default_section_name = config[ANNOTATION_CONFIG_SECTIONS_STRUCTURE][ANNOTATION_CONFIG_DEFAULT_HEADER]

    sections_header_maps = config[ANNOTATION_CONFIG_SECTIONS_STRUCTURE][ANNOTATION_CONFIG_HEADERS]
    for header_map in sections_header_maps:
        for section_name in header_map['values']:
            section_name_key_map[section_name.lower()] = header_map['key']


set_configuration()
