//! Serveur statique Rust, autonome : toutes les pages et les ressources sont dans le binaire.
//! Rust/Axum derrière un reverse proxy HTTPS tel que Caddy.

use axum::{
    body::Body,
    http::{header, HeaderMap, HeaderValue, Method, Request, StatusCode},
    response::Response,
    routing::get,
    Router,
};
use include_dir::{include_dir, Dir};
use std::{env, net::SocketAddr};

static DIST: Dir<'static> = include_dir!("$CARGO_MANIFEST_DIR/dist");

const CSP: &str = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'none'";

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let bind = env::var("BIND_ADDR").unwrap_or_else(|_| "127.0.0.1:8080".to_owned());
    let addr: SocketAddr = bind.parse()?;
    let listener = tokio::net::TcpListener::bind(addr).await?;
    let app = Router::new()
        .route("/healthz", get(|| async { "ok\n" }))
        .fallback(serve_asset);

    println!("Portfolio prêt sur http://{addr} (HTTPS à terminer dans Caddy)");
    axum::serve(listener, app)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await?;
    Ok(())
}

/// Qualité d'un codage HTTP Accept-Encoding. Ne pas servir Brotli si br;q=0.
fn accepts_encoding(value: &str, encoding: &str) -> bool {
    let mut wildcard: Option<f32> = None;
    for item in value.split(',') {
        let mut pieces = item.trim().split(';');
        let name = pieces.next().unwrap_or("").trim();
        let mut quality: f32 = 1.0;
        for part in pieces {
            if let Some(q) = part.trim().strip_prefix("q=") {
                quality = q.parse::<f32>().unwrap_or(0.0);
            }
        }
        if name.eq_ignore_ascii_case(encoding) {
            return quality > 0.0;
        }
        if name == "*" {
            wildcard = Some(quality);
        }
    }
    wildcard.unwrap_or(0.0) > 0.0
}

fn common_headers(headers: &mut HeaderMap) {
    headers.insert("x-content-type-options", HeaderValue::from_static("nosniff"));
    headers.insert("x-frame-options", HeaderValue::from_static("DENY"));
    headers.insert("referrer-policy", HeaderValue::from_static("strict-origin-when-cross-origin"));
    headers.insert("permissions-policy", HeaderValue::from_static("camera=(), microphone=(), geolocation=()"));
    headers.insert("x-permitted-cross-domain-policies", HeaderValue::from_static("none"));
    headers.insert("content-security-policy", HeaderValue::from_static(CSP));
}

/// Redirection permanente des anciens chemins HTML et des slashs finaux.
fn canonical_redirect(path: &str) -> Option<&'static str> {
    match path {
        "/index.html" => Some("/"),
        "/mentions-legales.html" | "/mentions-legales/" => Some("/mentions-legales"),
        "/confidentialite.html" | "/confidentialite/" => Some("/confidentialite"),
        _ => None,
    }
}

fn redirect_to(path: &'static str) -> Response {
    let mut response = Response::new(Body::empty());
    *response.status_mut() = StatusCode::PERMANENT_REDIRECT;
    response.headers_mut().insert(header::LOCATION, HeaderValue::from_static(path));
    response.headers_mut().insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=3600"));
    common_headers(response.headers_mut());
    response
}

/// Les URLs publiques des pages ne montrent aucune extension .html.
fn public_asset_path(path: &str) -> &str {
    match path {
        "/" => "index.html",
        "/mentions-legales" => "mentions-legales.html",
        "/confidentialite" => "confidentialite.html",
        _ => path.trim_start_matches('/'),
    }
}

/// Retourne la page magazine correspondant au code, avec son statut HTTP réel.
/// Une réponse d'erreur ne doit pas être mise en cache par le navigateur.
fn error_page(status: StatusCode, head_only: bool) -> Response {
    let filename = format!("errors/{}.html", status.as_u16());
    let (body, content_type) = match DIST.get_file(&filename) {
        Some(file) => (file.contents(), "text/html; charset=utf-8"),
        None => ("Le site est momentanément indisponible.\n".as_bytes(), "text/plain; charset=utf-8"),
    };
    let mut response = Response::new(if head_only { Body::empty() } else { Body::from(body) });
    *response.status_mut() = status;
    let headers = response.headers_mut();
    common_headers(headers);
    headers.insert(header::CONTENT_TYPE, HeaderValue::from_static(content_type));
    headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    headers.insert("x-robots-tag", HeaderValue::from_static("noindex, nofollow"));
    headers.insert(header::CONTENT_LENGTH, HeaderValue::from_str(&body.len().to_string()).expect("valid length"));
    if status == StatusCode::METHOD_NOT_ALLOWED {
        headers.insert(header::ALLOW, HeaderValue::from_static("GET, HEAD"));
    }
    if status == StatusCode::SERVICE_UNAVAILABLE {
        headers.insert(header::RETRY_AFTER, HeaderValue::from_static("120"));
    }
    response
}

fn mime(path: &str) -> String {
    if path.ends_with(".xml") { return "application/xml; charset=utf-8".to_string(); }
    if path.ends_with(".webmanifest") { return "application/manifest+json; charset=utf-8".to_string(); }
    let raw = mime_guess::from_path(path).first_or_octet_stream();
    match raw.essence_str() {
        "text/html" | "text/css" | "text/javascript" | "application/javascript" | "application/xml" | "text/plain" => {
            format!("{}; charset=utf-8", raw.essence_str())
        }
        _ => raw.essence_str().to_owned(),
    }
}

async fn serve_asset(request: Request<Body>) -> Response {
    let head_only = request.method() == Method::HEAD;
    if request.method() != Method::GET && !head_only {
        return error_page(StatusCode::METHOD_NOT_ALLOWED, false);
    }

    let request_path = request.uri().path();
    // Un mode maintenance optionnel permet de présenter une vraie page 503.
    // Les assets /assets/ et le favicon restent accessibles pour son style.
    if matches!(request_path, "/" | "/mentions-legales" | "/confidentialite")
        && env::var("MAINTENANCE_MODE").as_deref() == Ok("1")
    {
        return error_page(StatusCode::SERVICE_UNAVAILABLE, head_only);
    }
    // Les pages d'erreur internes ne sont jamais des URLs publiques.
    if request_path.starts_with("/errors/") {
        return error_page(StatusCode::FORBIDDEN, head_only);
    }
    if let Some(canonical) = canonical_redirect(request_path) {
        return redirect_to(canonical);
    }

    // Aucune exploration de répertoire, aucune traversée de chemins ou dotfile.
    // Les pages .html sont servies seulement depuis leurs URLs propres.
    let path = public_asset_path(request_path);
    if path.starts_with('.') || path.contains("..") || path.ends_with(".br") || path.ends_with(".gz") {
        return error_page(StatusCode::FORBIDDEN, head_only);
    }
    if path.is_empty()
        || path.contains("..")
        || path.contains('\\')
        || path.contains('%')
        || !path.bytes().all(|c| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_' | b'.' | b'/'))
    {
        return error_page(StatusCode::NOT_FOUND, head_only);
    }

    let Some(file) = DIST.get_file(path) else {
        // Une page principale absente du binaire est une erreur interne,
        // contrairement à une URL inconnue (404).
        let status = if matches!(request_path, "/" | "/mentions-legales" | "/confidentialite") {
            StatusCode::INTERNAL_SERVER_ERROR
        } else {
            StatusCode::NOT_FOUND
        };
        return error_page(status, head_only);
    };
    // Ne jamais exposer directement les fichiers intermédiaires compressés.
    let accepts = request.headers().get(header::ACCEPT_ENCODING)
        .and_then(|v| v.to_str().ok()).unwrap_or("");
    let br = format!("{path}.br");
    let gz = format!("{path}.gz");
    let (selected, coding) = if accepts_encoding(accepts, "br") && DIST.get_file(&br).is_some() {
        (DIST.get_file(&br).expect("known Brotli file"), Some("br"))
    } else if accepts_encoding(accepts, "gzip") && DIST.get_file(&gz).is_some() {
        (DIST.get_file(&gz).expect("known gzip file"), Some("gzip"))
    } else {
        (file, None)
    };
    let bytes = selected.contents();
    let hash = blake3::hash(bytes).to_hex().to_string();
    let etag = format!("\"{}\"", &hash[..20]);
    let modified = request.headers().get(header::IF_NONE_MATCH)
        .and_then(|v| v.to_str().ok())
        .map(|value| value.split(',').any(|tag| {
            let tag = tag.trim();
            tag == "*" || tag.trim_start_matches("W/") == etag
        }))
        .unwrap_or(false);

    let mut response = if modified {
        let mut r = Response::new(Body::empty());
        *r.status_mut() = StatusCode::NOT_MODIFIED;
        r
    } else if request.method() == Method::HEAD {
        Response::new(Body::empty())
    } else {
        Response::new(Body::from(bytes))
    };
    let headers = response.headers_mut();
    common_headers(headers);
    headers.insert(header::VARY, HeaderValue::from_static("Accept-Encoding"));
    headers.insert(header::ETAG, HeaderValue::from_str(&etag).expect("valid ETag"));
    if path.starts_with("assets/") {
        // Assets avec un hash dans le nom, immuables entre versions.
        headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=31536000, immutable"));
    } else if path.ends_with(".html") || path == "robots.txt" || path == "sitemap.xml" {
        headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=0, must-revalidate"));
    } else {
        // Photos / logos / favicon remplacés sous le même nom.
        headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=3600"));
    }
    if !modified {
        headers.insert(header::CONTENT_TYPE, HeaderValue::from_str(&mime(path)).expect("valid MIME"));
        headers.insert(header::CONTENT_LENGTH, HeaderValue::from_str(&bytes.len().to_string()).expect("valid length"));
        if let Some(coding) = coding {
            headers.insert(header::CONTENT_ENCODING, HeaderValue::from_static(coding));
        }
    }
    response
}

#[cfg(test)]
mod tests {
    use super::{accepts_encoding, canonical_redirect, public_asset_path, serve_asset, error_page};
    use axum::{body::Body, http::{header, Request, StatusCode}};
    #[test]
    fn respects_encoding_qvalues() {
        assert!(accepts_encoding("gzip, br;q=1", "br"));
        assert!(!accepts_encoding("gzip, br;q=0", "br"));
        assert!(accepts_encoding("gzip;q=0.5", "gzip"));
        assert!(!accepts_encoding("", "gzip"));
    }

    #[test]
    fn public_routes_are_canonical() {
        assert_eq!(public_asset_path("/"), "index.html");
        assert_eq!(public_asset_path("/mentions-legales"), "mentions-legales.html");
        assert_eq!(public_asset_path("/confidentialite"), "confidentialite.html");
        assert_eq!(canonical_redirect("/index.html"), Some("/"));
        assert_eq!(canonical_redirect("/mentions-legales.html"), Some("/mentions-legales"));
        assert_eq!(canonical_redirect("/confidentialite.html"), Some("/confidentialite"));
    }

    #[tokio::test]
    async fn pages_respond_under_clean_urls() {
        for path in ["/", "/mentions-legales", "/confidentialite"] {
            let request = Request::builder().uri(path).body(Body::empty()).unwrap();
            let response = serve_asset(request).await;
            assert_eq!(response.status(), StatusCode::OK, "{path}");
            assert!(response.headers()[header::CONTENT_TYPE].to_str().unwrap().starts_with("text/html"));
        }
    }

    #[tokio::test]
    async fn legacy_urls_redirect_permanently() {
        for (old, new) in [
            ("/index.html", "/"),
            ("/mentions-legales.html", "/mentions-legales"),
            ("/confidentialite.html", "/confidentialite"),
            ("/mentions-legales/", "/mentions-legales"),
            ("/confidentialite/", "/confidentialite"),
        ] {
            let request = Request::builder().uri(old).body(Body::empty()).unwrap();
            let response = serve_asset(request).await;
            assert_eq!(response.status(), StatusCode::PERMANENT_REDIRECT, "{old}");
            assert_eq!(response.headers().get(header::LOCATION).and_then(|v| v.to_str().ok()), Some(new));
        }
    }

    #[tokio::test]
    async fn error_pages_keep_correct_http_status_and_html() {
        for (path, expected) in [
            ("/route-inexistante", StatusCode::NOT_FOUND),
            ("/.env", StatusCode::FORBIDDEN),
            ("/errors/500.html", StatusCode::FORBIDDEN),
            ("/index.html.br", StatusCode::FORBIDDEN),
        ] {
            let request = Request::builder().uri(path).body(Body::empty()).unwrap();
            let response = serve_asset(request).await;
            assert_eq!(response.status(), expected, "{path}");
            assert!(response.headers()[header::CONTENT_TYPE].to_str().unwrap().starts_with("text/html"));
            assert_eq!(response.headers()[header::CACHE_CONTROL], "no-store");
            assert_eq!(response.headers()["x-robots-tag"], "noindex, nofollow");
        }
        let request = Request::builder().method("POST").uri("/").body(Body::empty()).unwrap();
        let response = serve_asset(request).await;
        assert_eq!(response.status(), StatusCode::METHOD_NOT_ALLOWED);
        assert_eq!(response.headers()[header::ALLOW], "GET, HEAD");
    }

    #[tokio::test]
    async fn social_image_and_seo_files_are_served() {
        for (path, prefix) in [
            ("/robots.txt", "text/plain"),
            ("/sitemap.xml", "application/xml"),
            ("/og/portfolio.jpg", "image/jpeg"),
        ] {
            let req = Request::builder().uri(path).body(Body::empty()).unwrap();
            let res = serve_asset(req).await;
            assert_eq!(res.status(), StatusCode::OK, "{path}");
            assert!(res.headers()[header::CONTENT_TYPE].to_str().unwrap().starts_with(prefix), "{path}");
        }
    }

    #[test]
    fn server_error_pages_are_packaged() {
        for status in [StatusCode::INTERNAL_SERVER_ERROR, StatusCode::SERVICE_UNAVAILABLE] {
            let response = error_page(status, false);
            assert_eq!(response.status(), status);
            assert_eq!(response.headers()[header::CONTENT_TYPE], "text/html; charset=utf-8");
        }
    }

}

