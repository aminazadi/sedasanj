import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Link } from "react-router-dom";

import type { Root } from "mdast";
import type { AssistantExportFile } from "../types";
import { ExportFileLink } from "./AssistantExportFiles";
import { appendExportLinks, exportDownloadPath } from "./assistantExportLinks.mjs";

type MarkdownMessageProps = {
  content: string;
  print?: boolean;
  standalone?: boolean;
  files?: AssistantExportFile[];
  linkCallIds?: boolean;
};

const CALL_ID_RE = /\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi;

function linkifyCallIds(content: string): string {
  return content.replace(CALL_ID_RE, (id) => `[${id}](/calls/${id})`);
}

export default function MarkdownMessage({ content, print, standalone, files = [], linkCallIds = false }: MarkdownMessageProps) {
  const rendered = linkCallIds ? linkifyCallIds(content) : content;
  return (
    <div className="markdown-message min-w-0">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, () => (tree: Root) => appendExportLinks(tree, files)]}
        skipHtml
        components={{
          a: ({ children, href, node: _node, ...props }) => {
            const file = files.find((item) => exportDownloadPath(item) === href);
            if (file) return <ExportFileLink file={file}>{children}</ExportFileLink>;
            return !standalone && href?.startsWith("/calls/")
              ? <Link {...props} to={href}>{children}</Link>
              : <a {...props} href={href} target="_blank" rel="noreferrer noopener">{children}</a>;
          },
          ...(print ? { img: () => null } : {}),
          table: ({ children, ...props }) => (
            <div className="my-3 overflow-x-auto">
              <table {...props}>{children}</table>
            </div>
          ),
        }}
      >
        {rendered}
      </ReactMarkdown>
    </div>
  );
}
