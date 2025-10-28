import { generateAiSuggestions } from '../src/services/aiSuggestions.js';

describe('AI suggestions', () => {
  test('generateAiSuggestions defaults', () => {
    const results = generateAiSuggestions('awesome', { maxSuggestions: 3 });
    expect(results).toEqual([
      'myawesomehub.com',
      'getawesomeapp.com',
      'tryawesomely.com'
    ]);
  });

  test('generateAiSuggestions custom lists', () => {
    const results = generateAiSuggestions('data', {
      maxSuggestions: 2,
      prefixes: [''],
      suffixes: ['hub', 'zone'],
      extensions: ['.com', '.io']
    });
    expect(results).toEqual(['datahub.com', 'datazone.io']);
  });

  test('generateAiSuggestions requires base word', () => {
    expect(() => generateAiSuggestions('', { maxSuggestions: 1 })).toThrow('base_word must be provided');
  });
});
