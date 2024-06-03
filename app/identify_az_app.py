import json
import os

import requests
from flask import Flask
from flask import request
from werkzeug.utils import secure_filename

from code.util import io_util

ALLOWED_EXTENSIONS = {'pdf'}

app = Flask(__name__)

CONFIG_PATH = "/config/config.json"

with open(CONFIG_PATH, "r") as fp:
    config = json.load(fp)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def upload_paper(working_dir, pdf_paper, paper_id):
    if pdf_paper and allowed_file(pdf_paper.filename):
        filename = secure_filename(str(paper_id) + ".pdf")
        if not io_util.path_exits(working_dir):
            io_util.mkdir(working_dir)
        pdf_paper.save(io_util.join(working_dir, filename))


def discourse_section_annotation(working_dir, paper_id):
    parser_host = config['services_info']['discourse_annotator']['host']
    parser_end_point = config['services_info']['discourse_annotator']['end_point']
    #
    with open(io_util.join(working_dir, str(paper_id) + ".pdf"), "rb") as a_file:
        file_dict = {"pdf_article": a_file}
        discourse_section_annotation_response = requests.post(parser_host + parser_end_point,
                                                              verify=False,
                                                              files=file_dict,
                                                              data={"paper_id": paper_id}) 
    io_util.write_json(io_util.join(working_dir, str(paper_id) + '_discourse_section.json'),
                       discourse_section_annotation_response.json())
    return discourse_section_annotation_response.json()['title']


def extract_abstract_sentences(working_dir, paper_id):
    discourse_section = io_util.read_json(io_util.join(working_dir, str(paper_id) + '_discourse_section.json'))
    abstract_sentences = []
    for field in discourse_section['fields']:
        if field['annotation']['discourse_section']['section_id'] == 'ABSTRACT':
            abstract_sentences = abstract_sentences + field['text']

    io_util.write_list_to_file(io_util.join(working_dir, str(paper_id) + '_abstract_sent.txt'), abstract_sentences)


def construct_abstract_sentences_request(working_dir, paper_id):
    sentences = io_util.read_file_into_list(io_util.join(working_dir, str(paper_id) + '_abstract_sent.txt'))
    return {"doc_id": str(paper_id), "abstract_sentences": sentences}


def classify_abstract_sentences(abstract_sent_classification_request, working_dir, paper_id):
    classifier_host = config['services_info']['abstract_classifier']['host']
    classifier_end_point = config['services_info']['abstract_classifier']['end_point']

    response = requests.post(classifier_host + classifier_end_point, verify=False, json=abstract_sent_classification_request)

    sent_tag_map = []
    for sent in response.json()['abstract_sentences']:
        sent_tag_map.append({"sent": sent['text'], "tag": config['az_mapping'][sent['az_annotation']]})
    return io_util.write_json(io_util.join(working_dir, str(paper_id) + '_abstract_sent_classification.json'),
                              sent_tag_map)


def prepare_solr_input(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'indexing_and_quering/index_file_builder.py') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.json') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_solr_input.json')

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def index_to_solr(working_dir, paper_id):
    prepare_solr_input(working_dir, paper_id)

    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'indexing_and_quering/solr_indexer.py') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_solr_input.json') \
          + ' ' + config['services_info']['solr']['core'] \
          + ' --solr_host ' + config['services_info']['solr']['host']

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def extend_abstract(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'indexing_and_quering/abstract_expander.py') \
          + ' ' + str(paper_id) \
          + ' ' + config['services_info']['solr']['core'] \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_abstract_sent.txt') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_abstract_expansion') \
          + ' --solr_host ' + config['services_info']['solr']['host']

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def get_section_selected_paragraph_clusters(working_dir, paper_id):
    sections_name_list = get_sections_name_list(working_dir, paper_id)
    abstract_sent_paragraphs = io_util.read_json(
        io_util.join(working_dir, str(paper_id) + '_abstract_expansion_lmjm.json'))

    sections_selected_paragraphs_map = {}
    selected_paragraphs_set = set()
    paragraph_id_sentences_map = get_paragraph_id_sentences_list(working_dir, paper_id)

    for sent_par_map in abstract_sent_paragraphs:
        n = min(5, len(sent_par_map['similar_paragraphs']))
        for i in range(n):
            paragraph_info = sent_par_map['similar_paragraphs'][i]
            if paragraph_info['paragraph_id'] in selected_paragraphs_set:
                continue
            if paragraph_info['section_name'] not in sections_selected_paragraphs_map:
                sections_selected_paragraphs_map[paragraph_info['section_name']] = []
            sections_selected_paragraphs_map[paragraph_info['section_name']].append(
                {'paragraph_id': paragraph_info['paragraph_id'],
                 'text': paragraph_id_sentences_map[paragraph_info['paragraph_id']]})
            selected_paragraphs_set.add(paragraph_info['paragraph_id'])

    ordered_sections_selected_paragraphs_map = []
    for name in sections_name_list:
        selected_paragraphs = []
        if name in sections_selected_paragraphs_map:
            selected_paragraphs = sorted(sections_selected_paragraphs_map[name], key=lambda d: d['paragraph_id'])
        ordered_sections_selected_paragraphs_map.append(
            {'section_name': name, 'selected_paragraphs': selected_paragraphs})
    return ordered_sections_selected_paragraphs_map


def get_sections_name_list(working_dir, paper_id):
    paper_body = io_util.read_json(io_util.join(working_dir, str(paper_id) + '_discourse_section.json'))

    sections_name_list = []
    for field in paper_body['fields']:
        section_name = field['annotation']['discourse_section']['section_name']
        if section_name not in sections_name_list:
            sections_name_list.append(section_name)

    return sections_name_list


def get_paragraph_id_sentences_list(working_dir, paper_id):
    paper_body = io_util.read_json(io_util.join(working_dir, str(paper_id) + '_discourse_section.json'))

    paragraph_id_sentences_map = {}
    for field in paper_body['fields']:
        paragraph_id_sentences_map[field['paragraph_id']] = field['text']
    return paragraph_id_sentences_map


def generate_response(ordered_sections_selected_paragraphs_map, working_dir, paper_id):
    section_sent_map = [{'section_name': 'Abstract',
                         'selected_sentences': [{"par_id": 0, 'sentences': io_util.read_json(
                             io_util.join(working_dir, str(paper_id) + '_abstract_sent_classification.json'))}]}
                        ]

    request_data = construct_merged_paragraphs_request(ordered_sections_selected_paragraphs_map, paper_id)
    classifier_host = config['services_info']['abstract_classifier']['host']
    classifier_end_point = config['services_info']['abstract_classifier']['end_point']

    response = requests.post(classifier_host + classifier_end_point, verify=False, json=request_data)
    par_sent_tag_map = get_par_sent_tag_map(response)

    for section in ordered_sections_selected_paragraphs_map:
        if section['section_name'].lower() == 'abstract':
            continue
        par_annotated_sent_map = []
        for par in section['selected_paragraphs']:
            annotated_sentences = []

            for sent in par['text']:
                annotated_sentences.append({"sent": sent,
                                            "tag": par_sent_tag_map[sent] if sent in par_sent_tag_map else 'Claim'})
            par_annotated_sent_map.append({"par_id": par['paragraph_id'], 'sentences': annotated_sentences})
        section_sent_map.append({'section_name': section['section_name'], 'selected_sentences': par_annotated_sent_map})
    return section_sent_map


def construct_merged_paragraphs_request(ordered_sections_selected_paragraphs_map, paper_id):
    request_data = {"doc_id": str(paper_id), "abstract_sentences": []}
    for section in ordered_sections_selected_paragraphs_map:
        if section['section_name'].lower() == 'abstract':
            continue
        for par in section['selected_paragraphs']:
            request_data['abstract_sentences'].extend(par['text'])
    return request_data


def get_par_sent_tag_map(az_response):
    par_sent_tag_map = {}
    for sent in az_response.json()['abstract_sentences']:
        par_sent_tag_map[sent['text']] = config['az_mapping'][sent['az_annotation']]
    return par_sent_tag_map


@app.route('/identify_az', methods=['POST'])
def identify_az():
    pdf_paper = request.files['pdf_article']
    paper_id = request.form['paper_id']
    working_dir = io_util.join(config['app_data']['tmp_data_dir'], str(paper_id))

    # 1. upload the paper to the local
    upload_paper(working_dir, pdf_paper, paper_id)

    # 3. discourse section annotation
    print("Annotating discourse sections ...")
    title = discourse_section_annotation(working_dir, paper_id)

    # 4. extracting abstract sentences
    print("Extracting abstract sentences")
    extract_abstract_sentences(working_dir, paper_id)

    # 5. Json request for abstract sentences classification
    print("Constructing abstract sent classification request")
    abstract_sent_classification_request = construct_abstract_sentences_request(working_dir, paper_id)

    # 6. classify the abstract sentences to zones
    print("Classifying the abstract sentences to zones")
    classify_abstract_sentences(abstract_sent_classification_request, working_dir, paper_id)

    # 7. solr indexing
    print("Indexing to solr")
    index_to_solr(working_dir, paper_id)

    # 8. expand abstract
    print("Expanding the abstract")
    extend_abstract(working_dir, paper_id)

    ordered_sections_selected_paragraphs_map = get_section_selected_paragraph_clusters(working_dir, paper_id)
    return {"paper_id": paper_id,
            "title": title,
            "sections": generate_response(ordered_sections_selected_paragraphs_map, working_dir, paper_id)}
