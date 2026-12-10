"""Selenium tests for the Student Notes app. APP_URL points at the deployed app."""
import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.environ.get("APP_URL", "http://localhost:5000")


@pytest.fixture
def driver():
    opts = Options()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"):
        opts.add_argument(arg)
    d = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=opts)
    d.implicitly_wait(5)
    yield d
    d.quit()


def test_home_page_loads(driver):
    driver.get(APP_URL)
    assert driver.title == "Student Notes"
    assert driver.find_element(By.ID, "heading").text == "Student Notes"
    assert "FA23-BSE-106" in driver.page_source


def test_add_note_is_saved_in_database(driver):
    title = f"Selenium note {int(time.time())}"
    driver.get(APP_URL)
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "body").send_keys("Created by an automated Selenium test")
    driver.find_element(By.ID, "add-btn").click()
    # reload: the note must come back from MySQL, not from the form
    driver.get(APP_URL)
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title in titles


def test_delete_note(driver):
    title = f"To delete {int(time.time())}"
    driver.get(APP_URL)
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "body").send_keys("This note will be deleted")
    driver.find_element(By.ID, "add-btn").click()
    xpath = f"//div[@class='note'][h3[@class='note-title' and text()='{title}']]"
    note = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath)))
    note.find_element(By.CLASS_NAME, "delete-btn").click()
    WebDriverWait(driver, 10).until(EC.staleness_of(note))  # wait for the page to reload
    driver.get(APP_URL)
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title not in titles


def test_health_reports_database(driver):
    driver.get(APP_URL + "/health")
    assert '"status":"ok"' in driver.page_source.replace(" ", "")
    assert "mysql" in driver.page_source
