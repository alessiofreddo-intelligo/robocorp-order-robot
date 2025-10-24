from robocorp.tasks import task
from robocorp import browser

from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF

import os
import shutil



# We map the names from the CSV to their respective radio button IDs
body_mapping = {str(i): f"id-body-{i}" for i in range(1, 7)}


@task
def order_robots_from_RobotSpareBin():
    """
    - Orders robots from RobotSpareBin Industries Inc.
    - Saves the order HTML receipt as a PDF file.
    - Saves the screenshot of the ordered robot.
    - Embeds the screenshot of the robot to the PDF receipt.
    - Creates ZIP archive of the receipts and the images.
    """
    browser.configure(
        slowmo=100,
    )
    open_robot_order_website()
    download_csv_order_file()
    fill_form_with_csv_order_file()
    archive_receipts()


def open_robot_order_website():
    """Navigate to RobotSpareBin Industries Inc. robot order page"""
    page = browser.goto("https://robotsparebinindustries.com/#/robot-order")
    close_annoying_modal()

def close_annoying_modal():
    """Close the annoying modal that appears on the robot order page"""
    page = browser.page()
    page.click("button:text('Ok')")

def download_csv_order_file():
    """Download the csv order file from RobotSpareBin Industries Inc."""
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True)

def fill_and_submit_order_form(order_rep):
    """Fill and submit the robot sales form with the given data"""
    page = browser.page()
    page.select_option("#head", order_rep["Head"])

    # Body
    body_id = body_mapping.get(str(order_rep["Body"]), None)
    page.click(f"#{body_id}")

    # Legs
    page.fill("input[type='number']", order_rep["Legs"])

    # Address
    page.fill("#address", order_rep["Address"])

    # Submit the order (the site is flaky, so try again several times if it does not work)
    for i in range(5):  # max 5 attempts
        try:
            # click the Order button
            page.click("button:has-text('Order')")
            # wait for the receipt to appear: if it arrives, break the loop
            page.wait_for_selector("#receipt", timeout=3000)
            break
        except Exception:
            # if it fails, reload the page and try again
            continue


    receipt_html = collect_results()
    img_path = screenshot_robot(order_rep["OrderNumber"])
    store_receipt_as_pdf(order_rep["OrderNumber"], receipt_html, img_path)

    # New order
    try:
        page.click("button:text('Order another robot')")
        close_annoying_modal()
    except Exception:
        page.goto("https://robotsparebinindustries.com/#/robot-order")
        close_annoying_modal()

def fill_form_with_csv_order_file():
    """Read the downloaded csv order file and return the data"""
    os.makedirs("output/robot_receipts", exist_ok=True)
    os.makedirs("output/robot_screenshot", exist_ok=True)

    rows = Tables().read_table_from_csv("orders.csv")

    for i,row in enumerate(rows,start=1):
        row["OrderNumber"] = i
        fill_and_submit_order_form(row)
                        
def collect_results():
    """Collects the results after submitting the order form"""
    page = browser.page()
    page.wait_for_selector("#receipt")
    return page.locator("#receipt").inner_html()

def store_receipt_as_pdf(order_number, receipt_html, img_path):
    pdf = PDF()
    pdf_path = f"output/robot_receipts/receipt_{order_number}.pdf"

    html_doc = f"""
    <html>
      <body>
        {receipt_html}
        <img src="{os.path.abspath(img_path).replace('\\', '/')}" alt="Robot"/>
      </body>
    </html>
    """

    pdf.html_to_pdf(html_doc, pdf_path)
    return pdf_path

    
def screenshot_robot(order_number):
    """Takes a screenshot of the ordered robot and saves it to output/robot_screenshot/"""
    page = browser.page()
    path = f"output/robot_screenshot/robot_{order_number}.png"
    page.locator("#robot-preview-image").screenshot(path=path)
    return path

def archive_receipts():
    """Creates a ZIP archive of the receipts and the images"""
    shutil.make_archive("output/robot_archive", 'zip', "output/robot_receipts")