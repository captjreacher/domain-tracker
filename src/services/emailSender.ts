import { setTimeout as delay } from "node:timers/promises";
import nodemailer from "nodemailer";

class MockResponse {
  status_code: number;
  text: string;

  constructor(status_code: number, text = "") {
    this.status_code = status_code;
    this.text = text;
  }
}

async function mock_get(url: string): Promise<MockResponse> {
  console.log(`Mock HTTP GET: ${url}`);
  await delay(50);
  if (url.includes("taken") || Math.random() < 0.5) {
    const error_code = [404, 500, 403][Math.floor(Math.random() * 3)];
    const error_text = `Simulated error page for status ${error_code}`;
    return new MockResponse(error_code, error_text);
  }
  return new MockResponse(200, "Simulated success page");
}

export let user_email = process.env.SENDER_EMAIL ?? "sender@example.com";
export const delay_seconds = 60 * 60;

const scheduledTasks = new Set<NodeJS.Timeout>();

export async function is_domain_available(domain_name: string): Promise<[boolean, string]> {
  const response = await mock_get(`https://api.example.com/check?domain=${domain_name}`);
  if ([200, 201].includes(response.status_code)) {
    return [true, "Available"];
  }
  return [false, `Failed: HTTP ${response.status_code}`];
}

export async function check_domain(name: string): Promise<[string, boolean, string][]> {
  const tlds = ["com", "net", "org", "io", "co"];
  const base_tld_variations = tlds.map((tld) => `${name}.${tld}`);

  const suffixes = ["-pro", "-io", "-tech"];
  const final_variations = [...base_tld_variations];
  for (const base_variation of base_tld_variations) {
    for (const suffix of suffixes) {
      final_variations.push(`${base_variation}-${suffix}`);
    }
  }

  const domain_check_results: [string, boolean, string][] = [];
  console.log(`\n--- Checking domain: ${name} ---`);
  for (const domain_name_to_check of final_variations) {
    const [is_avail, status_msg] = await is_domain_available(domain_name_to_check);
    domain_check_results.push([domain_name_to_check, is_avail, status_msg]);
    if (is_avail) {
      console.log(`  [+] Available: ${domain_name_to_check} (${status_msg})`);
    } else {
      console.log(`  [-] Not Available/Error: ${domain_name_to_check} (${status_msg})`);
    }
  }

  const actually_available_domains = domain_check_results.filter(([, avail]) => avail).map(([domain]) => domain);

  if (actually_available_domains.length) {
    console.log(`\nAvailable domains for '${name}': ${actually_available_domains.join(", ")}`);
    await send_email(user_email, `Domain Check Results for '${name}'`, domain_check_results);
  } else {
    console.log(`\nNo variations of '${name}' found available with current checks.`);
  }

  return domain_check_results;
}

export async function send_email(
  receiver_email: string,
  subject: string,
  results: [string, boolean, string][],
): Promise<boolean> {
  const message_body = results.map(([domain, , status]) => `${domain}: ${status}`).join("\n");
  const transporter = nodemailer.createTransport({
    host: process.env.SMTP_HOST ?? "smtp.example.com",
    port: Number(process.env.SMTP_PORT ?? "465"),
    secure: true,
    auth: {
      user: user_email,
      pass: process.env.EMAIL_PASSWORD ?? "",
    },
  });

  try {
    await transporter.sendMail({
      from: user_email,
      to: receiver_email,
      subject,
      text: message_body,
    });
    console.log("Email sent successfully!");
    return true;
  } catch (error) {
    console.error(`Error sending email: ${(error as Error).message}`);
    return false;
  }
}

export async function periodic_task(): Promise<void> {
  try {
    console.log(`\nRunning periodic task at ${new Date().toString()} (Timestamp: ${Date.now() / 1000})`);
    const domains_to_check = ["example", "testdomain", "taken-example"];
    const all_results_summary: string[] = [];

    for (const domain_base_name of domains_to_check) {
      const results = await check_domain(domain_base_name);
      if (results.length) {
        const available_for_summary = results.filter(([, avail]) => avail).map(([domain]) => domain);
        if (available_for_summary.length) {
          all_results_summary.push(
            `${domain_base_name} (Available: ${available_for_summary.join(", ")})`,
          );
        } else {
          all_results_summary.push(`${domain_base_name} (None available or all failed)`);
        }
      } else {
        all_results_summary.push(`${domain_base_name} (No results from check_domain)`);
      }
    }

    if (all_results_summary.length) {
      console.log(`Periodic task summary: ${all_results_summary.join("; ")}`);
    } else {
      console.log("Periodic task completed, no domains processed or no results to summarize.");
    }

    console.log(`Scheduling next check in ${delay_seconds} seconds.`);
    const handle = setTimeout(() => {
      periodic_task().catch((error) => console.error(`Error in periodic_task: ${error}`));
    }, delay_seconds * 1000);
    scheduledTasks.add(handle);
  } catch (error) {
    console.error(`Error in periodic_task: ${(error as Error).message}`);
  }
}

export async function main(): Promise<void> {
  console.log(`Initial scheduling of periodic_task. Will run in 5 seconds, then every ${delay_seconds} seconds.`);
  const handle = setTimeout(() => {
    periodic_task().catch((error) => console.error(`Error in periodic_task: ${error}`));
  }, 5000);
  scheduledTasks.add(handle);
  console.log("Starting scheduler...");
}

export function cancel_scheduled_tasks(): void {
  for (const handle of scheduledTasks) {
    clearTimeout(handle);
  }
  scheduledTasks.clear();
}

export const __private__ = {
  MockResponse,
  mock_get,
};
