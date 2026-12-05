import React, { useEffect, useState } from "react";
import { fetchAuthenticatedBlobUrl } from "../../services/httpClient";
import { Badge } from "./Badge";

export const SnapshotImage: React.FC<{ url?: string | null; alt: string }> = React.memo(
  ({ url, alt }) => {
    const [blobUrl, setBlobUrl] = useState<string | null>(null);

    useEffect(() => {
      let active = true;
      let createdUrl: string | null = null;

      if (!url) {
        setBlobUrl(null);
        return;
      }

      void fetchAuthenticatedBlobUrl(url).then((resolved) => {
        if (!active) {
          if (resolved) URL.revokeObjectURL(resolved);
          return;
        }
        createdUrl = resolved;
        setBlobUrl(resolved);
      });

      return () => {
        active = false;
        if (createdUrl) {
          URL.revokeObjectURL(createdUrl);
        }
      };
    }, [url]);

    if (!url || !blobUrl) {
      return <Badge tone="neutral">No Snapshot</Badge>;
    }

    return <img className="snapshot-preview" src={blobUrl} alt={alt} />;
  }
);
SnapshotImage.displayName = "SnapshotImage";
