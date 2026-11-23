import os
import time

import requests
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By

load_dotenv()
zillow_clone_url = str(os.getenv("ZILLOW_WEBISTE_URL"))
google_form_link = str(os.getenv("GOOGLE_FORM_LINK"))

response = requests.get(zillow_clone_url)

soup = BeautifulSoup(response.content, "html.parser")
listings_metadata_divs = soup.find_all("div", {"class": "StyledPropertyCardDataWrapper"})

addresses = []
prices = []
links = []

for metadata_div in listings_metadata_divs:
    a = metadata_div.find("a")
    span = metadata_div.select_one("span")
    addresses.append(a.text.strip())
    links.append(a.get("href"))
    prices.append(span.getText().strip().replace("/","+").split("+")[0])

chrome_options = webdriver.ChromeOptions()
chrome_options.add_experimental_option("detach", True)
driver = webdriver.Chrome(options=chrome_options)
driver.get(google_form_link)
time.sleep(1)

for i in range(len(addresses)):
    time.sleep(1)
    address_input = driver.find_element(By.XPATH, '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[1]/div/div/div[2]/div/div[1]/div/div[1]/input')
    address_input.send_keys(addresses[i])

    price_input = driver.find_element(By.XPATH, '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[2]/div/div/div[2]/div/div[1]/div/div[1]/input')
    price_input.send_keys(prices[i])

    link_input = driver.find_element(By.XPATH, '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[3]/div/div/div[2]/div/div[1]/div/div[1]/input')
    link_input.send_keys(links[i])

    submit = driver.find_element(By.XPATH, '//*[@id="mG61Hd"]/div[2]/div/div[3]/div[1]/div[1]/div')
    submit.click()

    time.sleep(1)

    a_tag_next = driver.find_element(By.XPATH, "//a[contains(text(), 'Submit another response')]")
    a_tag_next.click()

