import axios from "axios";

const base = import.meta.env.VITE_API_BASE || "/api";

export const client = axios.create({ baseURL: base });

export type Document = {
  id: string;
  filename: string;
  status: string;
  char_count: number;
  chunk_count: number;
  error_message: string | null;
  created_at: string;
};

export async function fetchDocuments(): Promise<Document[]> {
  const { data } = await client.get<Document[]>("/v1/documents");
  return data;
}

export async function deleteDocument(id: string): Promise<void> {
  await client.delete(`/v1/documents/${id}`);
}

export type SearchResult = {
  query: string;
  answer: string | null;
  grounded: boolean;
  results: {
    score: number;
    text: string;
    snippet: string;
    document_id: string;
    filename: string;
    chunk_index: number;
  }[];
  count: number;
};

export async function runSearch(
  q: string,
  limit: number,
  documentId: string | undefined,
): Promise<SearchResult> {
  const { data } = await client.post<SearchResult>("/v1/search", {
    query: q,
    limit,
    document_id: documentId || null,
  });
  return data;
}
