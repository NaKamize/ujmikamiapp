import { render, screen } from '@testing-library/react';
import ChatMarkdown from './ChatMarkdown';

test('preserves formatting and displays raw HTML as text', () => {
  render(<ChatMarkdown>{'**Projects** <em>Example</em>'}</ChatMarkdown>);
  expect(screen.getByText('Projects').tagName).toBe('STRONG');
  expect(screen.getByText(/<em>Example<\/em>/)).toBeInTheDocument();
});

test('displays image descriptions and allows only HTTPS links', () => {
  const markdown = '![Diagram](https://example.com/image.png) [Portfolio](https://example.com) [Local](http://example.com)';
  render(<ChatMarkdown>{markdown}</ChatMarkdown>);
  expect(screen.queryByRole('img')).not.toBeInTheDocument();
  expect(screen.getByText(/Diagram/)).toBeInTheDocument();
  expect(screen.getAllByRole('link')).toHaveLength(1);
  expect(screen.getByRole('link', { name: 'Portfolio' })).toHaveAttribute('href', 'https://example.com');
});
