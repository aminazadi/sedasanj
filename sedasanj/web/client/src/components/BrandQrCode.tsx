import type { ComponentProps } from "react";
import { QRCodeSVG } from "qrcode.react";

type BrandQrCodeProps = Omit<ComponentProps<typeof QRCodeSVG>, "fgColor" | "bgColor">;

export function BrandQrCode(props: BrandQrCodeProps) {
  return <QRCodeSVG {...props} fgColor="var(--brand-plum-deep)" bgColor="var(--brand-cream)" />;
}
