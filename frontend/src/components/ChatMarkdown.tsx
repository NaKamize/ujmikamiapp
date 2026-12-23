import Markdown from 'markdown-to-jsx';
import type { ReactNode } from 'react';

function ChatLink({ href, children }: { href?: string; children?: ReactNode }) {
  if (!href || !/^https:\/\//i.test(href)) return <>{children}</>;
  return <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>;
}

const options = {
  disableParsingRawHTML: true,
  overrides: {
    a: ChatLink,
    img: ({ alt }: { alt?: string }) => <>{alt}</>,
  },
};

export default function ChatMarkdown({ children }: { children: string }) {
  return <Markdown options={options}>{children}</Markdown>;
}
