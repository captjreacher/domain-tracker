import nodemailer from 'nodemailer';

export async function sendEmail({
  from,
  password,
  to,
  subject,
  body,
  host,
  port = 465
}, transportFactory = nodemailer.createTransport) {
  try {
    const transporter = transportFactory({
      host,
      port,
      secure: true,
      auth: {
        user: from,
        pass: password
      }
    });
    await transporter.sendMail({
      from,
      to,
      subject,
      text: body
    });
    return true;
  } catch (error) {
    return false;
  }
}

export default {
  sendEmail
};
