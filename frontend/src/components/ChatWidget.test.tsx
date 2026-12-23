import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ChatWidget from './ChatWidget';

describe('ChatWidget', () => {
  test('panel is closed by default and opens when the FAB is clicked', async () => {
    render(<ChatWidget />);

    const panel = screen.getByText(/ask about jozef's work/i).closest('.chat-widget__panel');
    expect(panel).not.toHaveClass('chat-widget__panel--open');

    await userEvent.click(screen.getByRole('button', { name: /open chat/i }));

    expect(panel).toHaveClass('chat-widget__panel--open');
  });

  test('shows the offline fallback message when no AI service URL is configured', async () => {
    render(<ChatWidget />);

    await userEvent.click(screen.getByRole('button', { name: /open chat/i }));
    await userEvent.type(screen.getByPlaceholderText(/ask a question/i), "What is Jozef's background?");
    await userEvent.click(screen.getByRole('button', { name: /send/i }));

    expect(await screen.findByText(/currently offline/i)).toBeInTheDocument();
  });
});

describe('ChatWidget startup', () => {
  const { TextEncoder, TextDecoder } = jest.requireActual('util');
  const originalDecoder = window.TextDecoder;
  const originalFetch = window.fetch;
  const originalUrl = process.env.REACT_APP_AI_SERVICE_URL;
  const fetchMock = jest.fn();
  const url = 'https://ai.example.com';
  function chatResponse() {
    const encoder = new TextEncoder();
    const read = jest.fn()
      .mockResolvedValueOnce({ done: false, value: encoder.encode('Hello ') })
      .mockResolvedValueOnce({ done: false, value: encoder.encode('Jozef!') })
      .mockResolvedValueOnce({ done: true });
    return { ok: true, body: { getReader: () => ({ read }) } };
  }

  beforeEach(() => {
    jest.useFakeTimers();
    process.env.REACT_APP_AI_SERVICE_URL = url;
    window.TextDecoder = TextDecoder;
    window.fetch = fetchMock;
  });

  afterEach(() => {
    jest.useRealTimers();
    window.TextDecoder = originalDecoder;
    window.fetch = originalFetch;
    fetchMock.mockReset();
    if (originalUrl === undefined) delete process.env.REACT_APP_AI_SERVICE_URL;
    else process.env.REACT_APP_AI_SERVICE_URL = originalUrl;
  });

  async function advance(ms: number) {
    await act(async () => { jest.advanceTimersByTime(ms); });
  }

  async function openAndSend() {
    render(<ChatWidget />);
    expect(fetchMock).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /open chat/i }));
    expect(fetchMock).toHaveBeenCalledWith(url + '/health', expect.anything());
    await userEvent.type(screen.getByPlaceholderText(/ask a question/i), 'Projects?');
    await userEvent.click(screen.getByRole('button', { name: /send/i }));
    await advance(0);
  }

  test('shares the opening probe and retries only health until ready', async () => {
    let finishProbe!: (result: { ok: boolean }) => void;
    fetchMock
      .mockReturnValueOnce(new Promise((resolve) => { finishProbe = resolve; }))
      .mockRejectedValueOnce(new TypeError('Network error'))
      .mockResolvedValueOnce({ ok: true })
      .mockResolvedValueOnce(chatResponse());
    await openAndSend();
    await advance(1000);
    expect(screen.getByRole('status')).toHaveTextContent(/starting up/i);
    expect(screen.getByPlaceholderText(/ask a question/i)).toBeDisabled();
    expect(fetchMock).toHaveBeenCalledTimes(1);

    await act(async () => { finishProbe({ ok: false }); });
    await advance(1000);
    await advance(1999);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await advance(1);
    expect(fetchMock.mock.calls.map(([endpoint]) => endpoint)).toEqual([
      url + '/health', url + '/health', url + '/health', url + '/api/v1/chat',
    ]);
    expect(fetchMock.mock.calls[3][1]).toMatchObject({
      method: 'POST', body: JSON.stringify({ query: 'Projects?' }),
    });
    expect(screen.getByText('Hello Jozef!')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(screen.getByPlaceholderText(/ask a question/i)).toBeEnabled();
  });

  test('bounds startup time and restores the unsent question', async () => {
    fetchMock.mockImplementation((_, { signal }) => new Promise((resolve, reject) => {
      signal.addEventListener('abort', () => reject(new Error('Timeout')));
    }));
    await openAndSend();
    await advance(60_000);
    await advance(1000);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await advance(300_000);
    expect(screen.getByText(/question was not sent/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/ask a question/i)).toHaveValue('Projects?');
    expect(screen.getByRole('button', { name: /send/i })).toBeEnabled();
    expect(fetchMock.mock.calls.map(([endpoint]) => endpoint)).toEqual([url + '/health', url + '/health']);
  });

  test('does not retry a failed chat request after a successful warmup', async () => {
    fetchMock.mockResolvedValueOnce({ ok: true }).mockResolvedValueOnce({ ok: false, status: 503 });
    await openAndSend();
    await advance(30_000);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(screen.getByText(/could not receive/i)).toBeInTheDocument();
  });
});
