import express, { type Express, type Request, type Response } from "express";
import cors from "cors";
import http from "http";
import pinoHttp from "pino-http";
import { logger } from "./lib/logger";
import { HealthCheckResponse } from "@workspace/api-zod";

const app: Express = express();

app.use(
  pinoHttp({
    logger,
    serializers: {
      req(req) {
        return {
          id: req.id,
          method: req.method,
          url: req.url?.split("?")[0],
        };
      },
      res(res) {
        return {
          statusCode: res.statusCode,
        };
      },
    },
  }),
);
app.use(cors());

/* Health check — handled by Express directly, no body parsing needed */
app.get("/api/healthz", (_req, res) => {
  const data = HealthCheckResponse.parse({ status: "ok" });
  res.json(data);
});

/*
 * Proxy ALL other requests to the Flask fitness app on port 5000.
 * We deliberately do NOT use express.json() / express.urlencoded() here
 * so that the raw request body stream is still intact and can be piped
 * through to Flask without losing the payload.
 */
app.use("/", (req: Request, res: Response) => {
  const options = {
    hostname: "127.0.0.1",
    port: 5000,
    path: req.url,
    method: req.method,
    headers: {
      ...req.headers,
      host: "127.0.0.1:5000",
    },
  };

  const proxyReq = http.request(options, (proxyRes) => {
    res.writeHead(proxyRes.statusCode ?? 502, proxyRes.headers);
    proxyRes.pipe(res, { end: true });
  });

  proxyReq.on("error", () => {
    res.status(502).send("App is starting up, please refresh in a moment.");
  });

  /* Pipe the raw request body (POST/PUT/PATCH) directly to Flask */
  req.pipe(proxyReq, { end: true });
});

export default app;
