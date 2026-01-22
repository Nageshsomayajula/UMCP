from Bio import Entrez

# Always set your email (required by NCBI)
Entrez.email = "replace with your email id"

def search_pubmed(query, max_results=10):
    """
    Search PubMed using NCBI Entrez API
    :param query: Search term (string)
    :param max_results: Number of articles to fetch
    :return: List of article summaries
    """
    handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results)
    record = Entrez.read(handle)
    handle.close()
    
    id_list = record["IdList"]
    
    if not id_list:
        return []
    
    # Fetch article details
    handle = Entrez.efetch(db="pubmed", id=",".join(id_list), rettype="medline", retmode="text")
    results = handle.read()
    handle.close()
    
    return results


# Example usage
if __name__ == "__main__":
    query = "most recent guidelines for microscopic hematuria"
    articles = search_pubmed(query, max_results=1)
    print(articles)