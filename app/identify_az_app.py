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


def parse_paper(working_dir, paper_name, paper_id):
    parser_host = config['services_info']['pdf_parser']['host']
    parser_end_point = config['services_info']['pdf_parser']['end_point']
    #
    with open(io_util.join(working_dir, paper_name), "rb") as a_file:
        file_dict = {"input": a_file}
        response = requests.post(parser_host + parser_end_point, files=file_dict)

    if response.status_code == 200:
        io_util.write_text_to_file(io_util.join(working_dir, str(paper_id) + ".tei.xml"), response.text)
        return True

    print(response.content)
    return False


# TODO: switch to API call
def discourse_section_annotation(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'annotation/discourse_section_annotation.py') \
          + ' ' + str(paper_id) \
          + ' ' + io_util.join(working_dir, str(paper_id) + '.tei.xml') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.xml')

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def extract_abstract_sentences(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'data_representation/abstract_sent_extractor.py') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.xml') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_abstract_sent.txt')

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def construct_abstract_sentences_request(working_dir, paper_id):
    sentences = io_util.read_file_into_list(io_util.join(working_dir, str(paper_id) + '_abstract_sent.txt'))

    return {"doc_id": str(paper_id), "abstract_sentences": sentences}


def classify_abstract_sentences(abstract_sent_classification_request, working_dir, paper_id):
    classifier_host = config['services_info']['abstract_classifier']['host']
    classifier_end_point = config['services_info']['abstract_classifier']['end_point']

    response = requests.post(classifier_host + classifier_end_point, json=abstract_sent_classification_request)

    sent_tag_map = []
    for sent in response.json()['abstract_sentences']:
        sent_tag_map.append({"sent": sent['text'], "tag": config['az_mapping'][sent['az_annotation']]})
    return io_util.write_json(io_util.join(working_dir, str(paper_id) + '_abstract_sent_classification.json'),
                              sent_tag_map)


def prepare_solr_input(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'indexing_and_quering/index_file_builder.py') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.xml') \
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


@app.route('/identify_az', methods=['POST'])
def identify_az():
    pdf_paper = request.files['pdf_article']
    paper_id = request.form['paper_id']
    working_dir = io_util.join(config['app_data']['tmp_data_dir'], str(paper_id))

    # 1. upload the paper to the local
    upload_paper(working_dir, pdf_paper, paper_id)

    # 2. pdf parsing
    print("Parsing the pdf ... ")
    pdf_parsed = parse_paper(working_dir, pdf_paper.filename, paper_id)
    if not pdf_parsed:
        return 'Fail'

    # 3. discourse section annotation
    print("Annotating discourse sections ...")
    discourse_section_annotation(working_dir, paper_id)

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

    return "success"
