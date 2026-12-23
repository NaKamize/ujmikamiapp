import ChatMarkdown from './ChatMarkdown';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ChatReadiness } from './chatReadiness';
import './ChatWidget.css';

const REQUEST_TIMEOUT_MS = Number(process.env.REACT_APP_AI_REQUEST_TIMEOUT_MS) || 240_000;
const OFFLINE_MESSAGE =
  'Notice: The local AI microservice is currently offline. To see this LangGraph agent run locally, clone the repository, run `docker compose up`, and refresh this page.';

type ChatStatus = 'idle' | 'starting' | 'waiting' | 'streaming';
type ChatRole = 'user' | 'assistant' | 'system';

interface ChatMessage {
  id: number;
  role: ChatRole;
  content: string;
}

let nextMessageId = 0;

function createMessage(role: ChatRole, content: string): ChatMessage {
  nextMessageId += 1;
  return { id: nextMessageId, role, content };
}

export default function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [status, setStatus] = useState<ChatStatus>('idle');
  const busy = status !== 'idle';

  const serviceUrl = process.env.REACT_APP_AI_SERVICE_URL;
  const [readiness] = useState(() => serviceUrl ? new ChatReadiness(serviceUrl) : null);
  const activeRequest = useRef<AbortController | null>(null);
  const feedRef = useRef<HTMLDivElement>(null);
  const stickToBottomRef = useRef(true);

  useEffect(() => {
    return () => {
      activeRequest.current?.abort();
      readiness?.cancel();
    };
  }, [readiness]);

  useEffect(() => {
    const feed = feedRef.current;
    if (feed && stickToBottomRef.current) {
      feed.scrollTop = feed.scrollHeight;
    }
  }, [messages, status]);

  function handleFeedScroll() {
    const feed = feedRef.current;
    if (!feed) return;
    const distanceFromBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight;
    stickToBottomRef.current = distanceFromBottom < 48;
  }

  function toggleChat() {
    if (!isOpen && !busy) {
      readiness?.checkHealth();
    }
    setIsOpen(!isOpen);
  }

  function addMessage(role: ChatRole, content: string) {
    const message = createMessage(role, content);
    setMessages((previous) => [...previous, message]);
    return message.id;
  }

  async function sendMessage(query: string) {
    addMessage('user', query);
    if (!readiness) {
      addMessage('system', OFFLINE_MESSAGE);
      return;
    }

    stickToBottomRef.current = true;
    setStatus('waiting');
    const controller = new AbortController();
    activeRequest.current = controller;

    const notice = window.setTimeout(() => setStatus('starting'), 1000);
    try {
      const ready = await readiness.waitUntilReady(controller.signal);
      window.clearTimeout(notice);
      if (controller.signal.aborted) return;

      if (!ready) {
        setInput(query);
        addMessage('system', 'The assistant is still unavailable. Your question was not sent. Please try again.');
        return;
      }

      setStatus('waiting');
      await requestAnswer(query, controller);
    } catch {
      if (controller.signal.aborted) {
        addMessage('system', 'The response timed out. Please try again.');
      } else {
        addMessage('system', 'Could not receive the answer. Please try again.');
      }
    } finally {
      activeRequest.current = null;
      setStatus('idle');
    }
  }

  async function requestAnswer(query: string, controller: AbortController) {
    const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const response = await fetch(`${serviceUrl}/api/v1/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        throw new Error(`Request failed with status ${response.status}`);
      }

      await displayAnswer(response.body);
    } finally {
      window.clearTimeout(timeout);
    }
  }

  async function displayAnswer(body: ReadableStream<Uint8Array>) {
    const reader = body.getReader();
    const decoder = new TextDecoder();
    let answerId: number | null = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      if (!chunk) continue;

      if (answerId === null) {
        setStatus('streaming');
        answerId = addMessage('assistant', chunk);
      } else {
        appendToMessage(answerId, chunk);
      }
    }
  }

  function appendToMessage(id: number, chunk: string) {
    setMessages((messages) => messages.map((message) => {
      if (message.id !== id) return message;
      return { ...message, content: message.content + chunk };
    }));
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const query = input.trim();
    if (!query || busy) return;
    setInput('');
    sendMessage(query);
  }

  return (
    <div className="chat-widget">
      <div className={`chat-widget__panel ${isOpen ? 'chat-widget__panel--open' : ''}`}>
        <div className="chat-widget__header">
          <span>Ask about Jozef&apos;s work</span>
          <button
            type="button"
            className="chat-widget__close"
            aria-label="Close chat"
            onClick={() => setIsOpen(false)}
          >
            ×
          </button>
        </div>

        <div className="chat-widget__feed" ref={feedRef} onScroll={handleFeedScroll}>
          {messages.length === 0 && (
            <div className="chat-widget__message chat-widget__message--system">
              Ask me anything about Jozef&apos;s projects, publications, or background.
            </div>
          )}
          {messages.map((message) => (
            <div
              key={message.id}
              className={`chat-widget__message chat-widget__message--${message.role}`}
            >
              {message.role === 'user'
                ? message.content
                : <ChatMarkdown>{message.content}</ChatMarkdown>}
            </div>
          ))}
          {status === 'starting' && (
            <div className="chat-widget__message chat-widget__message--system" role="status">
              The AI assistant is starting up. This may take a few minutes.
              Your question will be sent automatically.
            </div>
          )}
          {status === 'waiting' && (
            <div className="chat-widget__typing" aria-label="Agent is thinking">
              <span />
              <span />
              <span />
            </div>
          )}
        </div>

        <form className="chat-widget__composer" onSubmit={handleSubmit}>
          <input
            type="text"
            maxLength={1000}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ask a question..."
            disabled={busy}
          />
          <button type="submit" disabled={busy || input.trim().length === 0}>
            Send
          </button>
        </form>
      </div>

      <button
        type="button"
        className="chat-widget__fab"
        aria-label={isOpen ? 'Close chat' : 'Open chat'}
        onClick={toggleChat}
      >
        {isOpen ? '×' : '💬'}
      </button>
    </div>
  );
}
