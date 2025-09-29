import nltk
from collections import Counter
import re

try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('averaged_perceptron_tagger')
    nltk.data.find('maxent_ne_chunker')
    nltk.data.find('words')
except LookupError:
    import ssl
    try:
        _create_unverified_https_context = ssl._create_unverified_context
    except AttributeError:
        pass
    else:
        ssl._create_default_https_context = _create_unverified_https_context
    
    nltk.download('punkt', quiet=True)
    nltk.download('averaged_perceptron_tagger', quiet=True)
    nltk.download('maxent_ne_chunker', quiet=True)
    nltk.download('words', quiet=True)
    nltk.download('punkt_tab', quiet=True)

def extract_keywords(text: str, num_keywords: int = 3) -> list:
    """
    Extract the most frequent nouns from text.
    Returns a list of the top N most common nouns.
    """
    if not text or not text.strip():
        return []
    
    text = re.sub(r'[^\w\s]', ' ', text.lower())
    text = re.sub(r'\s+', ' ', text)
    
    try:
        tokens = nltk.word_tokenize(text)
    except:
        tokens = text.split()
    
    if not tokens:
        return []
    
    try:
        pos_tags = nltk.pos_tag(tokens)
        nouns = [word for word, pos in pos_tags if pos in ('NN', 'NNS', 'NNP', 'NNPS') and len(word) > 2]
    except:
        nouns = [word for word in tokens if len(word) > 3]
    
    if not nouns:
        nouns = [word for word in tokens if len(word) > 2][:num_keywords]
    
    noun_freq = Counter(nouns)
    most_common = noun_freq.most_common(num_keywords)
    
    return [noun for noun, _ in most_common]