import DOMPurify from "dompurify";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { defaultFooter, isSafeFooterUrl, trustHtmlAllowedAttributes, trustHtmlAllowedTags, trustHtmlAllowedUri, type FooterLink, type SiteContactSettingsValue } from "../../../shared/lib/siteFooter";
import { request } from "../api";
import logo from "../assets/sedasanj-refined-master.webp";
import eshareLogoLight from "../assets/eshare-logo-light.webp";
import eshareLogoDark from "../assets/eshare-logo-dark.webp";
import FooterSocialLinks from "./FooterSocialLinks";

/** Second layer after the admin editor: trust seals may only keep links and images. */
function sanitizeTrustHtml(html: string): string {
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: trustHtmlAllowedTags,
    ALLOWED_ATTR: trustHtmlAllowedAttributes,
    ALLOWED_URI_REGEXP: trustHtmlAllowedUri,
  });
}

export default function SiteFooter() {
  const [siteContact, setSiteContact] = useState<SiteContactSettingsValue>({ phone: "09399093062", trust_html: "", footer: defaultFooter });
  useEffect(() => {
    request<SiteContactSettingsValue>("/v1/site/contact-settings")
      .then((value) => setSiteContact({ ...value, footer: value.footer ?? defaultFooter }))
      .catch(() => undefined);
  }, []);
  const footer = siteContact.footer;
  const trustHtml = useMemo(() => sanitizeTrustHtml(siteContact.trust_html), [siteContact.trust_html]);
  function renderLink(link: FooterLink, index: number) {
    if (!isSafeFooterUrl(link.url)) return null;
    return link.url.startsWith("/")
      ? <Link key={index} to={link.url}>{link.label}</Link>
      : <a key={index} href={link.url}>{link.label}</a>;
  }
  return (
    <footer className="site-footer">
      <section className="site-footer-contact" aria-labelledby="site-footer-contact-title">
        <div className="site-container site-footer-contact-inner">
          <div><h2 id="site-footer-contact-title">{footer.contact_title}</h2><p>{footer.contact_description}</p></div>
          <a className="site-footer-phone" href={`tel:${siteContact.phone}`} dir="rtl">{siteContact.phone.replace(/\d/g, (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)])}</a>
        </div>
      </section>
      <div className="site-container site-footer-main">
        <div className="site-footer-brand">
          <Link to="/" aria-label="صداسنج، صفحه اصلی"><img className="site-logo" src={logo} alt="صداسنج"/></Link>
          <p>{footer.description}</p>
          {footer.address && <address className="site-footer-address">{footer.address}</address>}
          <FooterSocialLinks links={footer.social_links}/>
        </div>
        <nav className="site-footer-links" aria-label={footer.links_title || "لینک‌های پرکاربرد"}>{footer.links_title && <strong>{footer.links_title}</strong>}{footer.links.map(renderLink)}</nav>
        <nav className="site-footer-legal" aria-label="قوانین و حریم خصوصی">{footer.legal_links.map(renderLink)}</nav>
        <div className="site-footer-trust" aria-label="نمادهای اعتماد"><strong>{footer.trust_title}</strong>{trustHtml ? <div className="site-footer-trust-badges" dangerouslySetInnerHTML={{ __html: trustHtml }}/> : <div className="site-footer-trust-slots"><span aria-hidden="true">جایگاه نماد</span><span aria-hidden="true">جایگاه نماد</span></div>}</div>
      </div>
      <div className="site-container site-footer-partner" dir="rtl">
        <a className="site-footer-partner-logo" href="https://eshare.ir/" title="اشاره | eshare.ir" aria-label="اشاره، eshare.ir">
          <img className="eshare-logo-light" src={eshareLogoLight} alt="لوگوی اشاره - eshare.ir" width="52" height="49"/>
          <img className="eshare-logo-dark" src={eshareLogoDark} alt="" aria-hidden="true" width="52" height="49"/>
        </a>
        <p>محصولی از <a href="https://eshare.ir/">گروه مهندسی نرم افزار اشاره شرق</a></p>
      </div>
      <div className="site-container site-footer-bottom" dir="rtl">
        <small>{footer.copyright}</small>
        <small className="site-footer-credit" dir="ltr" lang="en">
          developed with ❤️ by <a href="https://t.me/Robolink_F1">ROBOLINK</a>
        </small>
      </div>
    </footer>
  );
}
