# LawTech checker streamlit app

By default, we use the OpenAI LLM (though you can customize, see `src/utils.py`). As a result you need to specify an `OPENAI_API_KEY` in an secrets.toml file in `.streamlit` folder.

Create a `.streamlit` folder in the root of the project and create a `secrets.toml` file in it.

Example `secrets.toml` file:

```
OPENAI_API_KEY = "<openai_api_key>"
```

# Law Comparison Tool

## Main Functions

### 1. tag_law(input_law_link: str)

This function takes a URL link to a law document, fetches its content, and tags each article with metadata using an AI model.

#### How it works:
1. Fetches the law document content from the provided URL using jina.ai.
2. Splits the document into individual articles.
3. Uses an OpenAI model to tag each article with metadata.
4. Returns a list of dictionaries containing the tagged metadata for each article.

#### Usage:
```python
tagged_law = tag_law("https://adilet.zan.kz/law-document")
```

### 2. compare_law(input_law_link: str, output_parser_model: BaseModel)

This function compares individual articles of an input law document with the entire pre-tagged constitution, analyzing their relations and differences.

#### How it works:
1. Loads a pre-tagged constitution from a CSV file and converts it to markdown format.
2. Tags the input law document using the `tag_law` function.
3. For each article in the input law:
   a. Converts the article to markdown format.
   b. Compares this single article markdown with the entire constitution markdown using an AI model.
4. Returns a DataFrame containing the original input law data along with the comparison results for each article.

#### Usage:
```python
comparison_results = compare_law("https://adilet.zan.kz/law-document", CustomOutputModel)
```

## Dependencies

- pandas
- requests
- OpenAI API (for the AI models)
- jina.ai (for URL to markdown conversion)
- A custom Settings class (for LLM configuration)
- Custom prompt templates (TAGGING_PROGRAM_PROMPT, TAGGING_TWO_LAWS)

## Setup

1. Ensure all required libraries are installed.
2. Set up your OpenAI API key in the environment.
3. Prepare the pre-tagged constitution CSV file at "data/csv/constitution_tagged.csv".
4. Define your custom output parser models (Pydantic BaseModels) for the desired comparison structure.

## Comparison Technique

The comparison process works as follows:
1. The entire pre-tagged constitution is converted to markdown format.
2. The input law is tagged and split into individual articles.
3. Each article of the input law is converted to markdown format.
4. The AI model compares each individual article markdown from the input law with the entire constitution markdown.
5. This process allows for a detailed, article-by-article comparison of the input law against the full context of the constitution.

## Notes for Interns

- The `tag_law` function is the foundation, providing metadata for individual law articles.
- The `compare_law` function builds on this to perform a comprehensive comparison with the constitution, article by article.
- Pay attention to the structure of the output parser model, as it defines what information is extracted during the comparison.
- Error handling is implemented in `tag_law`, but you may want to add more robust error handling and logging for production use.
- The AI models require significant computational resources and API calls, so be mindful of usage and costs.
- Understanding the markdown conversion process is crucial for interpreting the comparison results.