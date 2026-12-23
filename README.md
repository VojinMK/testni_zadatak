# AI Expense Processing Pipeline

The goal of this project is to automate the process of reviewing employee expense claims. The application reads the submitted claims and their corresponding PDF receipts, determines the expense category and checks whether each expense complies with the company's reimbursement policy. I also added a simple dashboard to make it easier to review the results and understand why a particular decision was made.

## Getting started

The application was developed and tested using Python 3.13.

### Installation

Clone the repository and navigate to the project directory.

```bash
git clone https://github.com/VojinMK/testni_zadatak.git
cd testni_zadatak
```

Create a virtual environment.

```bash
python -m venv .venv
```

Activate the virtual environment on Windows.

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS, use the following command.

```bash
source .venv/bin/activate
```

Install the required dependencies.

```bash
python -m pip install -r requirements.txt
```

### API configuration

Create a `.env` file in the root directory of the project. You can use the provided `.env.example` file as a template.

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

You can obtain a Gemini API key through [Google AI Studio](https://aistudio.google.com/api-keys).

### Input data

The repository includes the `claims.csv` file and the `documents` folder containing all 40 PDF receipts provided as part of the assignment. No additional input data configuration is required.

### Running the application

To process all claims and open the dashboard, run the following command.

```bash
python main.py
```

Once processing is complete, the results are saved to `results.csv` and the dashboard opens automatically in your default browser.

The application can also be executed without the dashboard.

```bash
python main.py --no-dashboard
```

If you only want to review previously generated results, you can run the dashboard separately.

```bash
python dashboard.py
```

It is also possible to inspect the AI analysis of an individual claim by providing its ID.

```bash
python ai_service.py 1
```

## How I approached the problem

I decided to divide the processing into three main steps involving the extraction of data from PDF documents, the analysis of their contents using Gemini and the application of the company's expense policy. Since the provided documents followed a similar structure, I used Python to extract monetary amounts directly from the receipts. I used Gemini for tasks that require understanding the context of a purchase, such as identifying expense categories and assessing whether the submitted description matches the actual items on the receipt.

I implemented the reimbursement rules separately in Python to ensure that the same rules are applied consistently across all claims. This also made it easier to test individual rules and modify them without having to change the AI prompt.

### Document processing

I used pypdf to extract text from the PDF documents. Since all the provided documents contained readable text and followed a similar structure, I was able to extract the monetary amounts directly from them. I used Python's Decimal type for financial calculations and checked whether the sum of individual items matched the document total. For duplicate detection, I compared the normalized text of each document. This allowed me to identify identical receipts even when they had different file names.

### AI integration

I chose Google Gemini Flash-Lite because it supports structured responses and its available request limits were suitable for processing the entire dataset. Each request contains the extracted receipt text and the description provided by the employee. The model is responsible for interpreting individual items, identifying their categories and assessing the business purpose of the expense. I used Pydantic to define the expected response structure and validate the results before passing them to the policy evaluation logic.

### Decision making

The final decision is made by applying the expense policy to the information extracted from the document and returned by the AI model.

One of the more interesting cases was a hotel invoice with a total amount of 140 EUR. Although the total exceeded the accommodation limit of 120 EUR per night, the actual room charge was 110 EUR. The remaining amount consisted of dinner and parking expenses. To handle situations like this, I classified individual items and calculated their amounts separately. This also allowed me to determine the dominant category when a document contained expenses from multiple categories.

### Additional assumptions

There were a few situations where I had to make assumptions about how a claim should be handled.

- If the same document was submitted multiple times, I flagged all related claims for manual review.
- If there was insufficient information to establish a business purpose, I forwarded the claim for manual review.
- If the submitted amount differed from the document total, I rejected the claim.
- If a receipt contained alcohol, I rejected the entire claim because partial reimbursement was outside the scope of the assignment.
- I treated taxi rides between midnight and 5 AM as an additional reason for manual verification. A late-night ride could still be business-related, so I decided to leave the final decision to the reviewer.

## Handling API limitations

To stay within the API rate limits, I introduced a minimum interval of 5.1 seconds between requests. I also implemented a retry mechanism with exponential backoff to handle temporary errors such as HTTP 429 and 503.

During development, I wanted to avoid sending the same documents to the API every time I changed the business logic. For this reason, I implemented local caching of successful AI responses. The cache takes into account the input data, prompt, model and response schema. This makes it possible to reuse previous responses while ensuring that changes to the AI configuration trigger a new analysis.

## Results

The application successfully processed all 40 claims from the provided dataset.

| Decision | Number of claims |
| --- | ---: |
| Approved | 22 |
| Rejected | 6 |
| Manual review | 12 |
| **Total** | **40** |

The generated [results.csv](results.csv) file is included in the repository. The dashboard provides an overview of the results and allows users to filter claims, search through descriptions and explanations, open the original receipts and download the results.

## Testing

I implemented eight unit tests covering different parts of the reimbursement policy, including boundary values, duplicate documents, mixed-category invoices and credit notes. The tests use predefined AI responses so that the business logic can be tested independently of the external API.

To run the tests, use the following command.

```bash
python -m unittest discover -s tests -v
```

## How I would prevent regressions

Before making changes to the prompt or switching to a different AI model, I would prepare a smaller set of manually verified examples covering different expense categories and situations. This would include duplicate receipts, alcohol purchases, incorrect amounts and expenses close to the reimbursement limits. For larger datasets, I would select a representative sample to keep the evaluation manageable. After each change, I would process the same examples again and compare the results with the expected values. For example, if a receipt containing alcohol was correctly rejected before the change but was approved afterwards, I would investigate what caused the difference. I would also automate these checks and gradually add new examples whenever an incorrect decision occurs. This would help me ensure that fixing one problem does not introduce another.

## What I would improve with more time

The current implementation works with the document structure provided in the assignment. With more time, I would focus on supporting a wider variety of invoice formats and introducing OCR for scanned receipts. I would also separate the configurable policy limits from the application code so that changes to the company's reimbursement policy could be made more easily.

Another improvement would be to extend the dashboard with a manual review workflow, allowing reviewers to approve or reject flagged claims and record the reasons behind their decisions. Finally, I would collect more examples of ambiguous expenses to evaluate and improve the reliability of the AI analysis.