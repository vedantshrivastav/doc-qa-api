from io import BytesIO

from pypdf import PdfReader


class PDFError(Exception):
    """Raised when we cannot get text out of an uploaded file."""


class PDFService:
    """Turns the bytes of a PDF file into plain text."""

    def extract_text(self, file_bytes: bytes) -> str:
        try:
            reader = PdfReader(BytesIO(file_bytes))
            pages = [page.extract_text() for page in reader.pages]
        except Exception as error:
            # A damaged file can make pypdf fail in many different ways,
            # so we catch them all and report one clear error.
            raise PDFError("The file is not a valid PDF, is damaged, or needs a password") from error

        text = self._clean("\n\n".join(pages))
        if not text:
            raise PDFError("No text found in the PDF. It may contain only scanned images")
        return text

    def _clean(self, text: str) -> str:
        # Remove characters that a database can refuse to store.
        text = text.replace("\x00", "")
        text = text.encode("utf-8", errors="ignore").decode("utf-8")
        return text.strip()
