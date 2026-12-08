import heapq
import math
from collections import Counter, defaultdict


class BM25:
    """BM25 keyword ranking over an inverted index, written from scratch."""

    def __init__(self, docs, k1=1.5, b=0.75):
        # docs: a list where each item is the list of tokens of one chunk
        self.k1, self.b = k1, b
        self.n = len(docs)
        self.doc_len = [len(tokens) for tokens in docs]
        self.avgdl = sum(self.doc_len) / self.n if self.n else 0.0

        # inverted index: term -> [(doc_number, term_frequency), ...]
        self.postings = defaultdict(list)
        for doc_no, tokens in enumerate(docs):
            for term, tf in Counter(tokens).items():
                self.postings[term].append((doc_no, tf))

        # idf: rare terms are worth more than common ones
        self.idf = {
            term: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5))
            for term, p in self.postings.items()
        }

    def search(self, query_tokens, k=5):
        scores = defaultdict(float)
        for term in set(query_tokens):
            if term not in self.postings:
                continue
            idf = self.idf[term]
            for doc_no, tf in self.postings[term]:
                length_norm = 1 - self.b + self.b * self.doc_len[doc_no] / self.avgdl
                scores[doc_no] += idf * tf * (self.k1 + 1) / (tf + self.k1 * length_norm)
        return heapq.nlargest(k, scores.items(), key=lambda item: item[1])