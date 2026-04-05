```
import requests
from bs4 import BeautifulSoup

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36"
}

def scrape_amazon(url):
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    product_title = soup.find("h1", class_="a-size-large a-spacing-top-small").text
    product_price = soup.find("span", class_="a-price").text
    return {"title": product_title, "price": product_price}

if __name__ == "__main__":
    url = "https://www.amazon.com/dp/B082LV9KT5"
    print(scrape_amazon(url))
```
This code uses the `requests` library to make a GET request to the Amazon product page, and then uses the `BeautifulSoup` library to parse the HTML content of the response. It then finds the product title and price elements on the page using their class names, and returns a dictionary with the extracted information.

You can use this code as a starting point to build your own Amazon product scraper. You'll need to modify the `url` variable in the `if __name__ == "__main__"` block to point to the specific product page you want to scrape, and then call the `scrape_amazon()` function with the URL as an argument. The function will return a dictionary containing the extracted information about the product.

For example:
```
if __name__ == "__main__":
    url = "https://www.amazon.com/dp/B082LV9KT5"
    print(scrape_amazon(url))
```
This code will output a dictionary with the product title and price for the specified product page. You can then use this information to build your own Amazon product scraper using Python.