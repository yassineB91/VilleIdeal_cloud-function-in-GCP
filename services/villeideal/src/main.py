from bs4 import BeautifulSoup
import pandas as pd
import requests
from task_manager import task_manager
from flask import Request
from json import loads, dumps
import logging
import os
import gcsfs

logging.basicConfig(level=logging.INFO)


def main(request: Request):

        bucket_path = os.environ.get("BUCKET_PATH")
        queue=os.environ.get("QUEUE_NAME")
        location=os.environ.get("LOCATION")
        dep_project=os.environ.get("DEP_PROJECT")
        url= os.environ.get("CF_URL") # cloud function endppint "https://europe-west1-gbl-ist-ve-datadesk-dev.cloudfunctions.net/daas-monitoring-bq-new"
        task_cf_invoker = os.environ.get("TASK_CF_INVOKER")



        kpi_list=["Environnement","Transports","Sécurité","Santé","Sports et loisirs","Culture","Enseignement","Commerces","Qualité de vie"]
        ville=[]
        logging.basicConfig(level=logging.INFO)
        request = request.get_data()
    # convert json request to a dict after decoding it
        try:
               logging.info("Decoding HTTP payload.")
               request_json = loads(request.decode())
        except ValueError as e:
               logging.error(f"Error decoding JSON: {e}")
               return "JSON Error", 400
        
        if request_json and "department" in request_json:
                 if ("city" in request_json and "city_url" in request_json) :
                        city=request_json["city"]
                        department=request_json["department"]
                        html= requests.get(request_json["city_url"])
                        soup= BeautifulSoup(html.content,"html.parser")
                        tr=soup.find_all("tr")
                        for element in tr:
                              axe=element.find("th")
                              note=element.find("td")
                              if axe is not None and note is not None and axe.text in kpi_list:
                                     line={"city":city,"axe":axe.text,"note":note.text}    
                                     ville.append(line)
                        file_name=pd.DataFrame(ville)
                        file_name=file_name.pivot(index="city",columns="axe", values='note')
                        file_name.to_csv(f'{bucket_path}/cities/{department}_{city}.csv')

                 else:
                        
                        yvelines=pd.read_csv(f'{bucket_path}/departments/{request_json["department"]}.csv')
                        department=request_json["department"]
                        ind=0
                        for row in yvelines.itertuples():
                               city_url=row.link
                               city=row.city
                               
                               payload={"department":department,"city":city,"city_url":city_url}
                               task_delay_seconds = ind * 3600  # One hour spacing (3600 seconds)
                               ind=ind+1
                               payload["task_delay_seconds"] = task_delay_seconds
                               task_manager(payload, queue, location, dep_project, url, task_cf_invoker)

if __name__ == "__main__":
       os.environ["BUCKET_PATH"]= "gs://villeideal"
       os.environ["QUEUE_NAME"]= "villeideal-scraping-queue"
       os.environ["LOCATION"]= "europe-west1"
       os.environ["DEP_PROJECT"]= "processing-dev-394419"
       os.environ["CF_URL"]= "https://europe-west1-processing-dev-394419.cloudfunctions.net/villeideal_scraping"
       os.environ["TASK_CF_INVOKER"]= "task-cf-invoker@processing-dev-394419.iam.gserviceaccount.com"

       payload={"department":"yvelines"}
       payload_str=dumps(payload)
       payload_encoded= payload_str.encode("utf-8")
       url="https://europe-west1-processing-dev-394419.cloudfunctions.net/villeideal_scraping"
       mock_request = Request.from_values(data=payload_encoded, content_type="application/json")
       main(mock_request)
               




