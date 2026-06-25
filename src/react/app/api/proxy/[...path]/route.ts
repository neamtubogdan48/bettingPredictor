import { NextRequest, NextResponse } from "next/server"

const BACKEND_URL = process.env.BACKEND_API_URL ?? "http://localhost:8000"
const BACKEND_API_KEY = process.env.BACKEND_API_KEY ?? ""

// Handles GET requests to the proxy route
export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params
  const queryString = request.nextUrl.searchParams.toString()
  // Construct the backend path by joining the path segments and appending the query string if present
  const backendPath = "/" + path.join("/") + (queryString ? `?${queryString}` : "")

  // Forward the request to the backend API
  const res = await fetch(`${BACKEND_URL}${backendPath}`, {
    headers: {
      "X-API-Key": BACKEND_API_KEY,
      "Accept": "application/json",
    },
  })

  // If the backend response is not OK, return an error response with the status and body
  if (!res.ok) {
    const body = await res.text().catch(() => "")
    return NextResponse.json(
      { error: `Backend ${res.status}: ${body || res.statusText}` },
      { status: res.status }
    )
  }

  // If the backend response is OK, parse the JSON data and return it to the client
  const data = await res.json()
  return NextResponse.json(data)
}
