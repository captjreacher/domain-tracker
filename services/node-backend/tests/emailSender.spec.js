import { jest } from '@jest/globals';
import { sendEmail } from '../src/services/emailSender.js';

describe('sendEmail', () => {
  const payload = {
    from: 'from@example.com',
    password: 'pw',
    to: 'to@example.com',
    subject: 'Subject',
    body: 'Body',
    host: 'smtp.example.com'
  };

  test('returns true when transport succeeds', async () => {
    const transporter = { sendMail: jest.fn().mockResolvedValue({}) };
    const factory = jest.fn().mockReturnValue(transporter);
    const result = await sendEmail(payload, factory);
    expect(result).toBe(true);
    expect(factory).toHaveBeenCalled();
    expect(transporter.sendMail).toHaveBeenCalledWith({
      from: payload.from,
      to: payload.to,
      subject: payload.subject,
      text: payload.body
    });
  });

  test('returns false when transport fails', async () => {
    const transporter = { sendMail: jest.fn().mockRejectedValue(new Error('fail')) };
    const factory = jest.fn().mockReturnValue(transporter);
    const result = await sendEmail(payload, factory);
    expect(result).toBe(false);
  });
});
