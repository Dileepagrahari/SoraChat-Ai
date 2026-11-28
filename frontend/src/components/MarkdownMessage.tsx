import { Children, isValidElement, useMemo, type ReactNode } from 'react'
import Markdown from 'react-markdown'
import type { Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { CopyButton } from './CopyButton'

interface CodeElementProps {
  className?: string
  children?: ReactNode
}

function CodeBlock({ code, language }: { code: string; language?: string }) {
  return (
    <div className="markdown-code-block">
      <div className="code-block-toolbar">
        <span>{language || 'Code'}</span>
        <CopyButton label="Copy code" text={code} className="code-copy-button" />
      </div>
      <pre>
        <code>{code}</code>
      </pre>
    </div>
  )
}

export function MarkdownMessage({ content }: { content: string }) {
  const components = useMemo<Components>(
    () => ({
      pre({ children }) {
        const code = Children.toArray(children)[0]
        if (isValidElement<CodeElementProps>(code) && code.type === 'code') {
          const language = code.props.className?.match(/language-([\w-]+)/)?.[1]
          return (
            <CodeBlock
              code={String(code.props.children ?? '').replace(/\n$/, '')}
              language={language}
            />
          )
        }
        return <pre className="markdown-pre">{children}</pre>
      },
    }),
    [],
  )

  return (
    <div className="markdown-message">
      <Markdown
        components={components}
        remarkPlugins={[remarkGfm]}
      >
        {content}
      </Markdown>
    </div>
  )
}
