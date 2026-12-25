function skillsLine(job, profile) {
  const skills = job.matched_skills?.length ? job.matched_skills : profile.skills || [];
  return skills.slice(0, 4).join(", ");
}

function signature(contact) {
  return [contact.name, contact.phone, contact.email, contact.linkedin].filter(Boolean).join("\n");
}

function experienceText(profile) {
  const years = Number(profile.experience_years) || 0;
  return years > 0 ? `${years}+ years of experience` : "hands-on experience";
}

export const TEMPLATE_TYPES = [
  { id: "referral", label: "Referral email" },
  { id: "linkedin", label: "LinkedIn note" },
  { id: "recruiter", label: "Recruiter email" },
  { id: "followup", label: "Follow-up" },
];

export function buildTemplate(type, job, profile, recipient) {
  const contact = profile.contact || {};
  const name = recipient?.trim() || "there";
  const me = contact.name || "[Your Name]";
  const skills = skillsLine(job, profile);
  const exp = experienceText(profile);
  const role = job.title;
  const company = job.company;

  if (type === "linkedin") {
    const note =
      `Hi ${name}, I'm ${me}, a developer with ${exp} in ${skills}. ` +
      `I'm applying for the ${role} role at ${company}. Would you be open to referring me? ` +
      `Happy to share my resume. Thank you!`;
    return { subject: "", body: note.length > 300 ? note.slice(0, 297) + "..." : note };
  }

  if (type === "recruiter") {
    return {
      subject: `Application: ${role} at ${company} - ${me}`,
      body: `Hi ${name},

I came across the ${role} opening at ${company} and would love to be considered.

I have ${exp}, mainly working with ${skills}. I think my background is a good fit for this role, and I can join with a short notice period.

Job link: ${job.url}

I've attached my resume. Could we set up a quick call to discuss? Thank you for your time.

Best regards,
${signature(contact) || me}`,
    };
  }

  if (type === "followup") {
    return {
      subject: `Following up: ${role} at ${company}`,
      body: `Hi ${name},

I hope you're doing well. I'm following up on my earlier message about the ${role} role at ${company}.

I'm still very interested, and happy to share anything else that helps (resume, portfolio, or a quick call).

Job link: ${job.url}

Thanks again for your help!

Best regards,
${signature(contact) || me}`,
    };
  }

  return {
    subject: `Referral request: ${role} at ${company}`,
    body: `Hi ${name},

I hope you're doing well. I'm ${me}, a software developer with ${exp}, working mainly with ${skills}.

I saw that ${company} is hiring for a ${role}, and I'm really interested in the role. Since you work at ${company}, I wanted to ask if you would be comfortable referring me for this position.

Job link: ${job.url}

Why I think I'm a good fit:
- ${exp} building production software
- Strong in ${skills}
- Comfortable owning features end to end

I've attached my resume. I'm happy to send anything else that makes the referral easier for you. Thank you so much for your time!

Best regards,
${signature(contact) || me}`,
  };
}
